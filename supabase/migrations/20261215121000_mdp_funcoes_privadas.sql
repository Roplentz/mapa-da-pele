-- Funções auxiliares da RLS saem da API pública (esquema mdp_priv, não exposto pelo PostgREST)
-- e as funções de gatilho deixam de ser chamáveis por RPC.

create schema if not exists mdp_priv;
revoke all on schema mdp_priv from public, anon;
grant usage on schema mdp_priv to authenticated;

alter function public.mdp_eh_coordenador() set schema mdp_priv;
alter function public.mdp_eh_meu_participante(uuid) set schema mdp_priv;
revoke execute on function mdp_priv.mdp_eh_coordenador(), mdp_priv.mdp_eh_meu_participante(uuid) from public, anon;
grant execute on function mdp_priv.mdp_eh_coordenador(), mdp_priv.mdp_eh_meu_participante(uuid) to authenticated;

create or replace function public.mdp_proteger_papel()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then return new; end if;
  if tg_op = 'INSERT' then
    if new.papel <> 'profissional' and not mdp_priv.mdp_eh_coordenador() then new.papel := 'profissional'; end if;
  elsif new.papel is distinct from old.papel and not mdp_priv.mdp_eh_coordenador() then
    raise exception 'Somente coordenadores alteram o papel de um profissional';
  end if;
  return new;
end $$;

revoke execute on function public.mdp_proteger_papel(), public.mdp_auditar(), public.mdp_sincronizar_pseudonimo(),
  public.mdp_calcular_anamnese(), public.mdp_atualizar_carimbo() from public, anon, authenticated;
