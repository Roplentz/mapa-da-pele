-- Mapa da Pele — esquema opcional para sincronizar o acompanhamento num projeto Supabase.
-- NÃO aplicado automaticamente. Hoje o app guarda tudo no navegador (IndexedDB).
-- Recomendação LGPD: sincronizar só métricas; fotos ficam no dispositivo ou em bucket privado com acesso restrito.

create table if not exists participantes (
  codigo text primary key check (codigo ~ '^[A-Z0-9_-]{1,20}$'),
  pesquisador uuid not null default auth.uid() references auth.users(id),
  criado_em timestamptz not null default now()
);

create table if not exists sessoes (
  id text primary key,
  participante text not null references participantes(codigo) on delete cascade,
  pesquisador uuid not null default auth.uid() references auth.users(id),
  data date not null,
  momento text,
  observacao text,
  versao_algoritmo text not null,
  deteccao text not null check (deteccao in ('classic','ai')),
  correcao_cor text not null,
  delta_e numeric,
  ita numeric,
  hayashi_grau int,
  px_por_mm numeric,
  foco numeric,
  indices jsonb not null,          -- {wr, red, pg, tex, sh} do rosto inteiro
  contagens jsonb not null,        -- {acne, spots, scars}
  qualidade jsonb not null,        -- avisos de qualidade da foto
  foto_path text,                  -- caminho no bucket privado (opcional)
  criado_em timestamptz not null default now()
);

create table if not exists metricas_zona (
  sessao text not null references sessoes(id) on delete cascade,
  zona smallint not null check (zona between 1 and 15),
  wr int, red int, pg int, tex int, sh int, acne int, spots int, scars int,
  primary key (sessao, zona)
);

alter table participantes enable row level security;
alter table sessoes enable row level security;
alter table metricas_zona enable row level security;

create policy "dono vê e edita participantes" on participantes for all using (pesquisador = auth.uid()) with check (pesquisador = auth.uid());
create policy "dono vê e edita sessões" on sessoes for all using (pesquisador = auth.uid()) with check (pesquisador = auth.uid());
create policy "dono vê e edita métricas" on metricas_zona for all
  using (exists (select 1 from sessoes s where s.id = sessao and s.pesquisador = auth.uid()))
  with check (exists (select 1 from sessoes s where s.id = sessao and s.pesquisador = auth.uid()));
