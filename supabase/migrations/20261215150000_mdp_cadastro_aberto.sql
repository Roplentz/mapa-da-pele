-- Mapa da Pele: cadastro aberto com limite de vagas
--
-- Quando mdp_priv.mdp_config.cadastro_aberto = true, qualquer e-mail cria conta até o limite
-- (contas no Auth, sem contar o coordenador principal). Fora disso, valem os convites.
-- mdp_vagas(): pública (anônimo), devolve só números para a tela de entrada e a página do projeto.
-- mdp_definir_cadastro(): só coordenador; liga/desliga e muda o limite.

create table mdp_priv.mdp_config (
  id smallint primary key default 1 check (id = 1),
  cadastro_aberto boolean not null default true,
  limite_contas int not null default 500 check (limite_contas between 0 and 100000),
  atualizado_em timestamptz not null default now()
);
revoke all on mdp_priv.mdp_config from public, anon, authenticated;
insert into mdp_priv.mdp_config(id) values (1);

create or replace function mdp_priv.mdp_contas_usadas()
returns int language sql stable security definer set search_path = '' as $$
  select count(*)::int from auth.users u where lower(coalesce(u.email,'')) not in (select a.email from mdp_priv.mdp_admins a);
$$;
create or replace function mdp_priv.mdp_cadastro_livre()
returns boolean language sql stable security definer set search_path = '' as $$
  select coalesce((select c.cadastro_aberto and mdp_priv.mdp_contas_usadas() < c.limite_contas from mdp_priv.mdp_config c where c.id = 1), false);
$$;
revoke execute on function mdp_priv.mdp_contas_usadas(), mdp_priv.mdp_cadastro_livre() from public, anon, authenticated;

create or replace function public.mdp_vagas()
returns json language sql stable security definer set search_path = '' as $$
  select json_build_object('aberto', c.cadastro_aberto, 'limite', c.limite_contas, 'usadas', u.n,
                           'restantes', greatest(c.limite_contas - u.n, 0))
  from mdp_priv.mdp_config c, (select mdp_priv.mdp_contas_usadas() n) u where c.id = 1;
$$;
comment on function public.mdp_vagas() is 'Pública de propósito: só números de vagas do cadastro aberto do Mapa da Pele.';
revoke execute on function public.mdp_vagas() from public;
grant execute on function public.mdp_vagas() to anon, authenticated;

create or replace function public.mdp_definir_cadastro(p_aberto boolean, p_limite int)
returns json language plpgsql security definer set search_path = '' as $$
begin
  if not mdp_priv.mdp_eh_coordenador() then raise exception 'Somente coordenadores alteram o cadastro'; end if;
  update mdp_priv.mdp_config set cadastro_aberto = p_aberto, limite_contas = p_limite, atualizado_em = now() where id = 1;
  insert into public.mdp_auditoria(tabela, operacao, registro) values ('mdp_config', 'UPDATE', json_build_object('aberto', p_aberto, 'limite', p_limite)::text);
  return public.mdp_vagas();
end $$;
revoke execute on function public.mdp_definir_cadastro(boolean, int) from public, anon;
grant execute on function public.mdp_definir_cadastro(boolean, int) to authenticated;

-- regra de cadastro do Auth (gatilho do outro app, alterada com autorização do Rodrigo)
create or replace function private.enforce_owner_only_auth_user()
returns trigger language plpgsql security definer
set search_path to 'auth', 'public', 'pg_temp' as $function$
begin
  if lower(coalesce(new.email,'')) <> 'plentz.rodrigo@gmail.com'
     and not mdp_priv.mdp_email_autorizado(coalesce(new.email,''))
     and not (tg_op = 'INSERT' and mdp_priv.mdp_cadastro_livre()) then
    raise exception 'This application is owner-only';
  end if;
  return new;
end; $function$;
