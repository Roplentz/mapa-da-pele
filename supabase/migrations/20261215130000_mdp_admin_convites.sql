-- Mapa da Pele: painel de administração e convites de profissionais
--
-- 1. mdp_priv.mdp_admins: e-mails que viram coordenador ao salvar o cadastro (o coordenador
--    principal do estudo). Fica fora da API pública.
-- 2. mdp_convites: lista de e-mails de profissionais convidados, mantida pelo coordenador no app.
--    O cadastro de um convidado marca o convite como aceito.
-- 3. mdp_proteger_papel passa a usar sempre o e-mail da conta (não o digitado) e impede que o
--    coordenador principal perca o papel.
-- 4. mdp_priv.mdp_email_autorizado(email): consulta usada pela regra de cadastro do Auth para
--    liberar convidados (a mudança nessa regra está em supabase/propostas/, pois o gatilho do Auth
--    pertence ao outro app do projeto).

create table mdp_priv.mdp_admins (
  email text primary key check (email = lower(email))
);
revoke all on mdp_priv.mdp_admins from public, anon, authenticated;
insert into mdp_priv.mdp_admins(email) values ('plentz.rodrigo@gmail.com');

create table public.mdp_convites (
  email text primary key check (email = lower(trim(email)) and email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'),
  nome text,
  convidado_por uuid default auth.uid() references public.mdp_profissionais(id) on delete set null,
  criado_em timestamptz not null default now(),
  aceito_em timestamptz
);
comment on table public.mdp_convites is 'E-mails de profissionais convidados pelo coordenador para usar o banco do estudo.';
create index mdp_convites_convidado_por on public.mdp_convites(convidado_por);
alter table public.mdp_convites enable row level security;
create policy conv_coordenador on public.mdp_convites for all to authenticated
  using ((select mdp_priv.mdp_eh_coordenador())) with check ((select mdp_priv.mdp_eh_coordenador()));
revoke all on public.mdp_convites from anon;

create or replace function mdp_priv.mdp_email_autorizado(p_email text)
returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from mdp_priv.mdp_admins a where a.email = lower(trim(p_email)))
      or exists (select 1 from public.mdp_convites c where c.email = lower(trim(p_email)));
$$;
revoke execute on function mdp_priv.mdp_email_autorizado(text) from public, anon, authenticated;

create or replace function public.mdp_proteger_papel()
returns trigger language plpgsql security definer set search_path = '' as $$
declare e text;
begin
  select lower(u.email) into e from auth.users u where u.id = new.id;
  if e is not null then new.email := e; end if;            -- o e-mail é sempre o da conta
  if auth.uid() is null then return new; end if;           -- painel do Supabase / serviço
  if tg_op = 'INSERT' then
    if exists (select 1 from mdp_priv.mdp_admins a where a.email = e) then
      new.papel := 'coordenador';
    elsif new.papel <> 'profissional' and not mdp_priv.mdp_eh_coordenador() then
      new.papel := 'profissional';
    end if;
    update public.mdp_convites set aceito_em = now() where email = e and aceito_em is null;
  elsif new.papel is distinct from old.papel then
    if not mdp_priv.mdp_eh_coordenador() then
      raise exception 'Somente coordenadores alteram o papel de um profissional';
    end if;
    if new.papel <> 'coordenador' and exists (select 1 from mdp_priv.mdp_admins a where a.email = e) then
      raise exception 'O coordenador principal do estudo não perde o papel';
    end if;
  end if;
  return new;
end $$;
revoke execute on function public.mdp_proteger_papel() from public, anon, authenticated;

-- quem já tem cadastro e está na lista de administradores vira coordenador agora
update public.mdp_profissionais p set papel = 'coordenador'
  from auth.users u where u.id = p.id and lower(u.email) in (select email from mdp_priv.mdp_admins);
