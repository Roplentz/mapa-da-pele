-- Mapa da Pele — banco de pesquisa (tabelas com prefixo mdp_, pois o projeto Supabase é compartilhado): profissionais, participantes, identificação isolada,
-- consentimento (TCLE), anamnese estruturada, procedimentos, sessões e métricas por zona.
--
-- Princípios (LGPD, art. 11 e 13):
--   * Identificação (nome, CPF, contato) fica só em participantes_identificacao, visível apenas ao
--     profissional responsável. Coordenadores veem dados pseudonimizados (código do participante).
--   * Toda escrita em tabelas com dados pessoais gera registro em auditoria.
--   * Fotos não vão para o banco: continuam no dispositivo (IndexedDB) ou em bucket privado futuro.

create extension if not exists pgcrypto with schema extensions;

-- ---------------------------------------------------------------------------------------------
-- Funções utilitárias
-- ---------------------------------------------------------------------------------------------

create or replace function public.mdp_atualizar_carimbo()
returns trigger language plpgsql set search_path = '' as $$
begin
  new.atualizado_em := now();
  return new;
end $$;

-- CPF: 11 dígitos com os dois dígitos verificadores corretos
create or replace function public.mdp_cpf_valido(c text)
returns boolean language plpgsql immutable set search_path = '' as $$
declare s int; d1 int; d2 int; i int;
begin
  if c is null then return true; end if;
  if c !~ '^[0-9]{11}$' or c ~ '^(\d)\1{10}$' then return false; end if;
  s := 0; for i in 1..9 loop s := s + substr(c, i, 1)::int * (11 - i); end loop;
  d1 := (s * 10) % 11; if d1 = 10 then d1 := 0; end if;
  s := 0; for i in 1..10 loop s := s + substr(c, i, 1)::int * (12 - i); end loop;
  d2 := (s * 10) % 11; if d2 = 10 then d2 := 0; end if;
  return d1 = substr(c, 10, 1)::int and d2 = substr(c, 11, 1)::int;
end $$;

-- ---------------------------------------------------------------------------------------------
-- Profissionais (1:1 com auth.users)
-- ---------------------------------------------------------------------------------------------

create table public.mdp_profissionais (
  id uuid primary key references auth.users(id) on delete cascade,
  nome text not null check (length(trim(nome)) >= 3),
  conselho text not null check (conselho in ('CREFITO','CRM','COREN','CRBM','CRF','CRN','CRO','outro')),
  registro text not null,
  uf_registro char(2) not null check (uf_registro ~ '^[A-Z]{2}$'),
  especialidade text,
  instituicao text,
  email text,
  telefone text,
  papel text not null default 'profissional' check (papel in ('profissional','coordenador')),
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
comment on table public.mdp_profissionais is 'Profissionais de saúde e pesquisadores que usam o app; papel coordenador vê dados pseudonimizados de todos.';

create or replace function public.mdp_eh_coordenador()
returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.mdp_profissionais p where p.id = auth.uid() and p.papel = 'coordenador');
$$;

-- Só um coordenador (ou o painel/serviço, sem auth.uid()) pode conceder o papel de coordenador
create or replace function public.mdp_proteger_papel()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then return new; end if;
  if tg_op = 'INSERT' then
    if new.papel <> 'profissional' and not public.mdp_eh_coordenador() then new.papel := 'profissional'; end if;
  elsif new.papel is distinct from old.papel and not public.mdp_eh_coordenador() then
    raise exception 'Somente coordenadores alteram o papel de um profissional';
  end if;
  return new;
end $$;

create trigger profissionais_papel before insert or update on public.mdp_profissionais
  for each row execute function public.mdp_proteger_papel();
create trigger profissionais_carimbo before update on public.mdp_profissionais
  for each row execute function public.mdp_atualizar_carimbo();

-- ---------------------------------------------------------------------------------------------
-- Participantes (pseudonimizados) e identificação (isolada)
-- ---------------------------------------------------------------------------------------------

create table public.mdp_participantes (
  id uuid primary key default gen_random_uuid(),
  codigo text not null unique check (codigo ~ '^[A-Z0-9_-]{1,20}$'),
  profissional_id uuid not null default auth.uid() references public.mdp_profissionais(id),
  ano_nascimento smallint check (ano_nascimento between 1900 and 2100),   -- copiado da identificação
  sexo text check (sexo in ('F','M','I')),                                -- sexo ao nascer (I = intersexo)
  situacao text not null default 'ativo' check (situacao in ('ativo','encerrado','retirado')),
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
create index mdp_participantes_profissional on public.mdp_participantes(profissional_id);
create trigger participantes_carimbo before update on public.mdp_participantes
  for each row execute function public.mdp_atualizar_carimbo();

create table public.mdp_participantes_identificacao (
  participante_id uuid primary key references public.mdp_participantes(id) on delete cascade,
  nome_completo text not null check (length(trim(nome_completo)) >= 3),
  nome_social text,
  cpf text unique check (public.mdp_cpf_valido(cpf)),
  data_nascimento date not null check (data_nascimento between '1900-01-01' and current_date),
  sexo_nascimento text not null check (sexo_nascimento in ('F','M','I')),
  identidade_genero text,
  cor_raca text check (cor_raca in ('branca','preta','parda','amarela','indigena','nao_declarada')), -- categorias do IBGE
  escolaridade text check (escolaridade in ('fundamental_incompleto','fundamental','medio','superior','pos_graduacao','nao_declarada')),
  ocupacao text,
  telefone text,
  email text,
  cep text check (cep is null or cep ~ '^[0-9]{8}$'),
  cidade text,
  uf char(2) check (uf is null or uf ~ '^[A-Z]{2}$'),
  contato_emergencia text,
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now()
);
comment on table public.mdp_participantes_identificacao is 'Dados identificáveis. Apenas o profissional responsável acessa; não entram em exportações de pesquisa.';
create trigger identificacao_carimbo before update on public.mdp_participantes_identificacao
  for each row execute function public.mdp_atualizar_carimbo();

-- Copia ano de nascimento e sexo para a tabela pseudonimizada (usados nas análises)
create or replace function public.mdp_sincronizar_pseudonimo()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  update public.mdp_participantes
     set ano_nascimento = extract(year from new.data_nascimento)::smallint,
         sexo = new.sexo_nascimento
   where id = new.participante_id;
  return new;
end $$;
create trigger identificacao_pseudonimo after insert or update on public.mdp_participantes_identificacao
  for each row execute function public.mdp_sincronizar_pseudonimo();

-- ---------------------------------------------------------------------------------------------
-- Consentimento (TCLE)
-- ---------------------------------------------------------------------------------------------

create table public.mdp_consentimentos (
  id uuid primary key default gen_random_uuid(),
  participante_id uuid not null references public.mdp_participantes(id) on delete cascade,
  versao_tcle text not null,
  data date not null default current_date,
  aceita_pesquisa boolean not null,
  aceita_uso_imagem boolean not null,          -- fotos usadas em publicações, com rosto
  aceita_contato_futuro boolean not null default false,
  registrado_por uuid not null default auth.uid() references public.mdp_profissionais(id),
  revogado_em timestamptz,
  criado_em timestamptz not null default now()
);
create index mdp_consentimentos_participante on public.mdp_consentimentos(participante_id);

-- ---------------------------------------------------------------------------------------------
-- Anamnese
-- ---------------------------------------------------------------------------------------------
-- Fototipo: questionário de Fitzpatrick (1988), 10 itens pontuados de 0 a 4 em três blocos
--   (disposição genética 4, reação ao sol 4, hábitos de bronzeamento 2). Soma 0–40:
--   0–7 I · 8–16 II · 17–24 III · 25–30 IV · > 30 V–VI (o profissional confirma V ou VI).
-- Fotoenvelhecimento: Glogau (1996) tipos 1–4. Rugas: Fitzpatrick–Goldman (1996), classe I–III e escore 1–9.
-- Acne: Investigator's Global Assessment (IGA, FDA) 0–4.

create table public.mdp_anamneses (
  id uuid primary key default gen_random_uuid(),
  participante_id uuid not null references public.mdp_participantes(id) on delete cascade,
  profissional_id uuid not null default auth.uid() references public.mdp_profissionais(id),
  data date not null default current_date,
  versao_formulario text not null,
  queixa_principal text,

  -- Fototipo e sol
  fitz_respostas smallint[] check (fitz_respostas is null or (cardinality(fitz_respostas) = 10
                                    and 0 <= all(fitz_respostas) and 4 >= all(fitz_respostas))),
  fitz_pontos smallint,                                  -- calculado
  fitz_tipo_questionario text,                           -- calculado: I, II, III, IV, V-VI
  fitz_tipo_clinico text check (fitz_tipo_clinico in ('I','II','III','IV','V','VI')),
  sol_horas_dia numeric(4,1) check (sol_horas_dia between 0 and 24),
  sol_trabalho_ao_ar_livre boolean,
  protetor_frequencia text check (protetor_frequencia in ('nunca','raramente','as_vezes','diario','diario_reaplica')),
  protetor_fps smallint check (protetor_fps between 0 and 100),
  bronzeamento_artificial boolean,
  queimaduras_solares_vida text check (queimaduras_solares_vida in ('nenhuma','1_a_5','6_a_10','mais_de_10')),

  -- Hábitos
  tabagismo text check (tabagismo in ('nunca','ex','atual')),
  cigarros_dia numeric(5,1) check (cigarros_dia >= 0),
  anos_fumando numeric(4,1) check (anos_fumando >= 0),
  anos_sem_fumar numeric(4,1) check (anos_sem_fumar >= 0),
  macos_ano numeric(6,1),                                -- calculado: cigarros/dia ÷ 20 × anos
  alcool_doses_semana numeric(5,1) check (alcool_doses_semana >= 0),
  sono_horas numeric(3,1) check (sono_horas between 0 and 24),
  agua_litros_dia numeric(3,1) check (agua_litros_dia between 0 and 15),

  -- Saúde
  condicoes_pele text[] not null default '{}',           -- acne, rosacea, melasma, dermatite_atopica, ...
  doencas_sistemicas text[] not null default '{}',       -- diabetes, tireoide, sop, autoimune, ...
  medicamentos jsonb not null default '[]',              -- [{nome, classe, inicio, fim}]
  isotretinoina_ultimos_12m boolean,
  retinoide_topico boolean,
  anticoncepcional_hormonal boolean,
  reposicao_hormonal boolean,
  fotossensibilizante boolean,
  corticoide boolean,
  alergias text,
  historico_queloide boolean,
  historico_cancer_pele boolean,
  gestante boolean,
  lactante boolean,
  fase_reprodutiva text check (fase_reprodutiva in ('pre_menopausa','perimenopausa','pos_menopausa','nao_se_aplica')),

  -- Cuidados com a pele (rotina atual)
  rotina jsonb not null default '{}',                    -- {limpeza, hidratante, protetor, retinoide, acidos, vitamina_c, maquiagem}

  -- Escalas do profissional
  glogau smallint check (glogau between 1 and 4),
  fws_classe smallint check (fws_classe between 1 and 3),
  fws_escore smallint check (fws_escore between 1 and 9),
  iga_acne smallint check (iga_acne between 0 and 4),
  observacoes text,

  respostas jsonb not null default '{}',                 -- formulário completo, para versões futuras
  criado_em timestamptz not null default now(),
  atualizado_em timestamptz not null default now(),
  constraint fws_coerente check (fws_classe is null or fws_escore is null or fws_classe = (fws_escore + 2) / 3)
);
create index mdp_anamneses_participante on public.mdp_anamneses(participante_id, data);

create or replace function public.mdp_calcular_anamnese()
returns trigger language plpgsql set search_path = '' as $$
declare s int;
begin
  if new.fitz_respostas is not null then
    select sum(v) into s from unnest(new.fitz_respostas) v;
    new.fitz_pontos := s;
    new.fitz_tipo_questionario := case when s <= 7 then 'I' when s <= 16 then 'II' when s <= 24 then 'III'
                                       when s <= 30 then 'IV' else 'V-VI' end;
  else
    new.fitz_pontos := null; new.fitz_tipo_questionario := null;
  end if;
  new.macos_ano := case when new.tabagismo in ('ex','atual') and new.cigarros_dia is not null and new.anos_fumando is not null
                        then round(new.cigarros_dia / 20.0 * new.anos_fumando, 1)
                        when new.tabagismo = 'nunca' then 0 end;
  if new.fws_escore is not null and new.fws_classe is null then new.fws_classe := (new.fws_escore + 2) / 3; end if;
  return new;
end $$;
create trigger anamneses_calculo before insert or update on public.mdp_anamneses
  for each row execute function public.mdp_calcular_anamnese();
create trigger anamneses_carimbo before update on public.mdp_anamneses
  for each row execute function public.mdp_atualizar_carimbo();

-- ---------------------------------------------------------------------------------------------
-- Procedimentos estéticos e terapêuticos prévios (podem confundir a medida de rugas e manchas)
-- ---------------------------------------------------------------------------------------------

create table public.mdp_procedimentos (
  id uuid primary key default gen_random_uuid(),
  participante_id uuid not null references public.mdp_participantes(id) on delete cascade,
  tipo text not null check (tipo in ('toxina_botulinica','preenchimento','bioestimulador','laser_ablativo',
        'laser_nao_ablativo','luz_pulsada','peeling_quimico','microagulhamento','radiofrequencia',
        'ultrassom_microfocado','eletroestimulacao','fotobiomodulacao','cirurgia','outro')),
  data date,
  data_aproximada boolean not null default false,
  regioes text[] not null default '{}',                  -- testa, glabela, periorbital, malar, nasolabial, perioral, mento, ...
  produto text,
  observacao text,
  registrado_por uuid not null default auth.uid() references public.mdp_profissionais(id),
  criado_em timestamptz not null default now()
);
create index mdp_procedimentos_participante on public.mdp_procedimentos(participante_id, data);

-- ---------------------------------------------------------------------------------------------
-- Sessões de foto e métricas (espelho do que o app guarda no navegador)
-- ---------------------------------------------------------------------------------------------

create table public.mdp_sessoes (
  id text primary key,                                   -- mesmo id da sessão no IndexedDB
  participante_id uuid not null references public.mdp_participantes(id) on delete cascade,
  profissional_id uuid not null default auth.uid() references public.mdp_profissionais(id),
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
  indices jsonb not null,
  contagens jsonb not null,
  qualidade jsonb not null default '[]',
  criado_em timestamptz not null default now()
);
create index mdp_sessoes_participante on public.mdp_sessoes(participante_id, data);

create table public.mdp_metricas_zona (
  sessao_id text not null references public.mdp_sessoes(id) on delete cascade,
  zona smallint not null check (zona between 1 and 15),
  wr int, red int, pg int, tex int, sh int, acne int, spots int, scars int,
  primary key (sessao_id, zona)
);

-- ---------------------------------------------------------------------------------------------
-- Auditoria (quem escreveu o quê e quando)
-- ---------------------------------------------------------------------------------------------

create table public.mdp_auditoria (
  id bigint generated always as identity primary key,
  quando timestamptz not null default now(),
  quem uuid default auth.uid(),
  tabela text not null,
  operacao text not null,
  registro text,
  participante_id uuid
);
create index mdp_auditoria_participante on public.mdp_auditoria(participante_id, quando);

create or replace function public.mdp_auditar()
returns trigger language plpgsql security definer set search_path = '' as $$
declare r jsonb; pid uuid;
begin
  r := to_jsonb(coalesce(new, old));
  pid := coalesce((r->>'participante_id')::uuid, case when tg_table_name = 'mdp_participantes' then (r->>'id')::uuid end);
  insert into public.mdp_auditoria(tabela, operacao, registro, participante_id)
  values (tg_table_name, tg_op, coalesce(r->>'id', r->>'participante_id', r->>'sessao_id'), pid);
  return coalesce(new, old);
end $$;

create trigger aud_participantes after insert or update or delete on public.mdp_participantes for each row execute function public.mdp_auditar();
create trigger aud_identificacao after insert or update or delete on public.mdp_participantes_identificacao for each row execute function public.mdp_auditar();
create trigger aud_consentimentos after insert or update or delete on public.mdp_consentimentos for each row execute function public.mdp_auditar();
create trigger aud_anamneses after insert or update or delete on public.mdp_anamneses for each row execute function public.mdp_auditar();
create trigger aud_procedimentos after insert or update or delete on public.mdp_procedimentos for each row execute function public.mdp_auditar();
create trigger aud_sessoes after insert or update or delete on public.mdp_sessoes for each row execute function public.mdp_auditar();

-- Leitura da identificação também fica registrada: o app busca nome e CPF só por esta função
create or replace function public.mdp_ler_identificacao(p_participante uuid)
returns setof public.mdp_participantes_identificacao
language plpgsql security invoker set search_path = '' as $$
begin
  insert into public.mdp_auditoria(tabela, operacao, registro, participante_id)
  values ('mdp_participantes_identificacao', 'SELECT', p_participante::text, p_participante);
  return query select * from public.mdp_participantes_identificacao where participante_id = p_participante;
end $$;

-- ---------------------------------------------------------------------------------------------
-- Segurança por linha (RLS)
-- ---------------------------------------------------------------------------------------------

create or replace function public.mdp_eh_meu_participante(p uuid)
returns boolean language sql stable security definer set search_path = '' as $$
  select exists (select 1 from public.mdp_participantes x where x.id = p and x.profissional_id = auth.uid());
$$;

alter table public.mdp_profissionais enable row level security;
alter table public.mdp_participantes enable row level security;
alter table public.mdp_participantes_identificacao enable row level security;
alter table public.mdp_consentimentos enable row level security;
alter table public.mdp_anamneses enable row level security;
alter table public.mdp_procedimentos enable row level security;
alter table public.mdp_sessoes enable row level security;
alter table public.mdp_metricas_zona enable row level security;
alter table public.mdp_auditoria enable row level security;

-- Profissionais: cada um vê e edita o próprio cadastro; coordenador vê todos
create policy prof_ver on public.mdp_profissionais for select to authenticated
  using (id = (select auth.uid()) or (select public.mdp_eh_coordenador()));
create policy prof_criar on public.mdp_profissionais for insert to authenticated
  with check (id = (select auth.uid()));
create policy prof_editar on public.mdp_profissionais for update to authenticated
  using (id = (select auth.uid()) or (select public.mdp_eh_coordenador()))
  with check (id = (select auth.uid()) or (select public.mdp_eh_coordenador()));

-- Participantes (pseudonimizados): responsável faz tudo; coordenador só lê
create policy part_ver on public.mdp_participantes for select to authenticated
  using (profissional_id = (select auth.uid()) or (select public.mdp_eh_coordenador()));
create policy part_criar on public.mdp_participantes for insert to authenticated
  with check (profissional_id = (select auth.uid()));
create policy part_editar on public.mdp_participantes for update to authenticated
  using (profissional_id = (select auth.uid())) with check (profissional_id = (select auth.uid()));
create policy part_apagar on public.mdp_participantes for delete to authenticated
  using (profissional_id = (select auth.uid()));

-- Identificação: SOMENTE o responsável (nem o coordenador)
create policy ident_tudo on public.mdp_participantes_identificacao for all to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)))
  with check ((select public.mdp_eh_meu_participante(participante_id)));

-- Dados clínicos: responsável faz tudo; coordenador só lê (pseudonimizado)
create policy cons_ver on public.mdp_consentimentos for select to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)) or (select public.mdp_eh_coordenador()));
create policy cons_escrever on public.mdp_consentimentos for insert to authenticated
  with check ((select public.mdp_eh_meu_participante(participante_id)));
create policy cons_editar on public.mdp_consentimentos for update to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id))) with check ((select public.mdp_eh_meu_participante(participante_id)));

create policy anam_ver on public.mdp_anamneses for select to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)) or (select public.mdp_eh_coordenador()));
create policy anam_criar on public.mdp_anamneses for insert to authenticated
  with check ((select public.mdp_eh_meu_participante(participante_id)) and profissional_id = (select auth.uid()));
create policy anam_editar on public.mdp_anamneses for update to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id))) with check ((select public.mdp_eh_meu_participante(participante_id)));
create policy anam_apagar on public.mdp_anamneses for delete to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)));

create policy proc_ver on public.mdp_procedimentos for select to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)) or (select public.mdp_eh_coordenador()));
create policy proc_criar on public.mdp_procedimentos for insert to authenticated
  with check ((select public.mdp_eh_meu_participante(participante_id)));
create policy proc_editar on public.mdp_procedimentos for update to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id))) with check ((select public.mdp_eh_meu_participante(participante_id)));
create policy proc_apagar on public.mdp_procedimentos for delete to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)));

create policy ses_ver on public.mdp_sessoes for select to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)) or (select public.mdp_eh_coordenador()));
create policy ses_criar on public.mdp_sessoes for insert to authenticated
  with check ((select public.mdp_eh_meu_participante(participante_id)) and profissional_id = (select auth.uid()));
create policy ses_editar on public.mdp_sessoes for update to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id))) with check ((select public.mdp_eh_meu_participante(participante_id)));
create policy ses_apagar on public.mdp_sessoes for delete to authenticated
  using ((select public.mdp_eh_meu_participante(participante_id)));

create policy met_ver on public.mdp_metricas_zona for select to authenticated
  using (exists (select 1 from public.mdp_sessoes s where s.id = sessao_id));   -- herda a RLS de sessoes
create policy met_escrever on public.mdp_metricas_zona for insert to authenticated
  with check (exists (select 1 from public.mdp_sessoes s where s.id = sessao_id and s.profissional_id = (select auth.uid())));
create policy met_editar on public.mdp_metricas_zona for update to authenticated
  using (exists (select 1 from public.mdp_sessoes s where s.id = sessao_id and s.profissional_id = (select auth.uid())));
create policy met_apagar on public.mdp_metricas_zona for delete to authenticated
  using (exists (select 1 from public.mdp_sessoes s where s.id = sessao_id and s.profissional_id = (select auth.uid())));

-- Auditoria: escrita só pelos gatilhos e pela função de leitura; leitura pelo próprio autor ou coordenador
create policy aud_ver on public.mdp_auditoria for select to authenticated
  using (quem = (select auth.uid()) or (select public.mdp_eh_coordenador()));
create policy aud_inserir_leitura on public.mdp_auditoria for insert to authenticated
  with check (quem = (select auth.uid()) and operacao = 'SELECT' and (select public.mdp_eh_meu_participante(participante_id)));

-- Nada para o papel anônimo (só nos objetos deste app; o projeto é compartilhado)
revoke all on public.mdp_profissionais, public.mdp_participantes, public.mdp_participantes_identificacao, public.mdp_consentimentos,
  public.mdp_anamneses, public.mdp_procedimentos, public.mdp_sessoes, public.mdp_metricas_zona, public.mdp_auditoria from anon;
revoke execute on function public.mdp_ler_identificacao(uuid), public.mdp_eh_coordenador(), public.mdp_eh_meu_participante(uuid) from anon, public;
grant execute on function public.mdp_ler_identificacao(uuid), public.mdp_eh_coordenador(), public.mdp_eh_meu_participante(uuid) to authenticated;

-- ---------------------------------------------------------------------------------------------
-- Visões de pesquisa (sem identificação; respeitam a RLS de quem consulta)
-- ---------------------------------------------------------------------------------------------

create view public.mdp_v_pesquisa_anamnese with (security_invoker = true) as
select p.codigo, p.ano_nascimento, p.sexo, a.data, a.versao_formulario,
       extract(year from a.data)::int - p.ano_nascimento as idade_aprox,
       a.fitz_pontos, a.fitz_tipo_questionario, a.fitz_tipo_clinico,
       a.sol_horas_dia, a.protetor_frequencia, a.protetor_fps, a.bronzeamento_artificial, a.queimaduras_solares_vida,
       a.tabagismo, a.macos_ano, a.alcool_doses_semana, a.sono_horas,
       a.condicoes_pele, a.isotretinoina_ultimos_12m, a.retinoide_topico, a.anticoncepcional_hormonal,
       a.reposicao_hormonal, a.fase_reprodutiva, a.glogau, a.fws_classe, a.fws_escore, a.iga_acne
from public.mdp_anamneses a join public.mdp_participantes p on p.id = a.participante_id;

create view public.mdp_v_pesquisa_sessoes with (security_invoker = true) as
select p.codigo, s.data, s.momento, s.versao_algoritmo, s.deteccao, s.correcao_cor, s.delta_e, s.ita,
       s.hayashi_grau, s.px_por_mm, s.foco, s.indices, s.contagens,
       (select max(pr.data) from public.mdp_procedimentos pr
         where pr.participante_id = s.participante_id and pr.tipo = 'toxina_botulinica' and pr.data <= s.data) as ultima_toxina
from public.mdp_sessoes s join public.mdp_participantes p on p.id = s.participante_id;

revoke all on public.mdp_v_pesquisa_anamnese, public.mdp_v_pesquisa_sessoes from anon;
