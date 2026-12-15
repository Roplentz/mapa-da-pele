-- PROPOSTA (não aplicada): liberar no Auth os e-mails convidados pelo coordenador do Mapa da Pele.
--
-- O projeto Supabase rodrigo-ai-os tem o gatilho private.enforce_owner_only_auth_user, do outro app,
-- que só aceita a conta plentz.rodrigo@gmail.com. Esta versão mantém essa regra e aceita também
-- os e-mails de mdp_convites (e de mdp_priv.mdp_admins). As tabelas do outro app têm RLS por
-- usuário (auth.uid() = user_id), então um convidado não enxerga os dados dele.
-- Aplicar só com autorização do dono do projeto.

create or replace function private.enforce_owner_only_auth_user()
returns trigger language plpgsql security definer
set search_path to 'auth', 'public', 'pg_temp' as $function$
begin
  if lower(coalesce(new.email,'')) <> 'plentz.rodrigo@gmail.com'
     and not mdp_priv.mdp_email_autorizado(coalesce(new.email,'')) then
    raise exception 'This application is owner-only';
  end if;
  return new;
end; $function$;
