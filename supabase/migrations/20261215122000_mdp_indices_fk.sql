-- Índices das chaves estrangeiras apontadas pelo assistente de desempenho do Supabase
create index if not exists mdp_anamneses_profissional on public.mdp_anamneses(profissional_id);
create index if not exists mdp_consentimentos_registrado_por on public.mdp_consentimentos(registrado_por);
create index if not exists mdp_procedimentos_registrado_por on public.mdp_procedimentos(registrado_por);
create index if not exists mdp_sessoes_profissional on public.mdp_sessoes(profissional_id);
