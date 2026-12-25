# Mapa da Pele PRO | Roadmap comercial

**16 de dezembro de 2026 · Base publicada 0.9.0 · Algoritmo 0.8.0 · Próxima entrega proposta [#4](https://github.com/Roplentz/mapa-da-pele/issues/4)**

O primeiro público são profissionais autônomos e pequenas clínicas de estética e fisioterapia dermatofuncional. O produto deve ajudar a repetir a fotografia em condições comparáveis, revisar os achados e explicar a evolução ao paciente. O primeiro teste de valor será observar se o profissional volta a usar o histórico na segunda consulta.

A versão 0.9.0 já oferece análise local, captura guiada, revisão manual de rugas, acompanhamento e PDF. Os sprints abaixo ampliam essas funções. O histórico técnico e as limitações continuam ao final desta página. Consulte também a [fila de execução](TAREFAS_CODEX.md) e o [protocolo científico](PROTOCOLO_VALIDACAO.md).

## Ordem das entregas

Cada linha representa um objetivo de versão. A proposta inicial é trabalhar em ciclos de duas semanas, rever capacidade após o primeiro ciclo e dividir entregas maiores antes de assumir datas. A versão 2.0 depende de evidências e não tem prazo fixado.

| Ordem | Versão | Resultado | Dependências | Acompanhar |
|---|---|---|---|---|
| 1 | 1.0 | Experiência PRO e painel de atendimento | 0.9.0 | [#4](https://github.com/Roplentz/mapa-da-pele/issues/4) |
| 2 | 1.1 | Cadastro e jornada do paciente | 1.0 | [#5](https://github.com/Roplentz/mapa-da-pele/issues/5) |
| 3 | 1.2 | Captura guiada e padronização | 1.1 | [#6](https://github.com/Roplentz/mapa-da-pele/issues/6) |
| 4 | 1.3 | Rugas em repouso e movimento | 1.2 | [#7](https://github.com/Roplentz/mapa-da-pele/issues/7) |
| 5 | 1.4 | Evolução por região e procedimento | 1.2 e 1.3 | [#8](https://github.com/Roplentz/mapa-da-pele/issues/8) |
| 6 | 1.5 | Relatórios e compartilhamento | 1.4 | [#9](https://github.com/Roplentz/mapa-da-pele/issues/9) |
| 7 | 1.6 | Pele AI com revisão profissional | 1.5 e revisão de privacidade | [#10](https://github.com/Roplentz/mapa-da-pele/issues/10) |
| 8 | 1.7 | Planos e operação comercial | 1.5 e liberação comercial | [#11](https://github.com/Roplentz/mapa-da-pele/issues/11) |
| 9 | 2.0 | Modelos próprios e validação independente | Protocolo, licenças e dados autorizados | [#12](https://github.com/Roplentz/mapa-da-pele/issues/12) |

Situação em 17/12/2026: 1.0 a 1.4 publicadas. A 1.3.3 trouxe a máscara de barba e bigode (algoritmo 0.8.1), o Face 3D e o Face 3D Studio. A 1.4 trouxe o painel de evolução com fotos alinhadas, o gráfico com datas de procedimentos, a tabela inicial, final e diferença por região com avisos de comparabilidade, o erro de medida só onde validado e a apresentação ao paciente. Em revisão: backup no Google Drive (#22) e Face 3D Multivista (#24).

**Agora · 1.0 a 1.2.** Testar o fluxo completo com dados fictícios. Antes de ampliar o piloto, confirmar que cadastro, recuperação de senha, saída e troca de conta mantêm a separação dos dados. Documentar o que fica no aparelho e o que pode ser recuperado após troca de navegador.

**Depois · 1.3 a 1.5.** Demonstrar uma reavaliação com duas datas, uma revisão manual, um procedimento registrado e dois relatórios. Verificar se o paciente entende o que mudou e quais limitações impedem comparar.

**Expansão · 1.6 e 1.7.** Após a 1.5, assistente e operação comercial podem seguir em paralelo. Priorizar a capacidade de atender e cobrar com segurança se o piloto demonstrar demanda. Manter o assistente opcional.

**Pesquisa contínua · 2.0.** Iniciar o desenho do estudo em paralelo à 1.0. A proposta histórica de 35 participantes é um piloto. A coordenação define o tamanho necessário para cada análise e documenta as aprovações aplicáveis antes da coleta. Reservar simetria, contorno, flacidez, densidade de rugas e novos mapas para avaliação científica até haver decisão de liberação por medida.

## Primeiro sprint · PRO 1.0

| Janela proposta | Trabalho | Evidência de conclusão |
|---|---|---|
| Dias úteis 1–2 | Registrar a jornada da 0.9.0 e testar o fluxo com zero, uma e várias sessões fictícias | Tempo, toques, abandonos e problemas por dispositivo |
| 3–5 | Painel com nova avaliação, histórico e retomada. Aplicar identidade visual, estados vazios e navegação responsiva | Ação inicial em até dois toques. Nenhum contador inventado |
| 6–8 | Priorizar foto, ferramentas e apresentação. Conferir marca da clínica e saída da apresentação | A foto permanece utilizável com zoom. Não exibir dados de terceiros |
| 9–10 | Testar regressão, conduzir demonstração e decidir próxima etapa | PR, testes, capturas fictícias, resultado em aparelho físico e decisão registrada |

Se a capacidade for insuficiente, concluir painel e navegação primeiro. Preservar a 0.9.0 como referência de reversão. O modo Pesquisa mantém os controles científicos e os avisos de licença.

## Como avaliar o piloto

| Indicador | Cálculo e uso |
|---|---|
| Tempo de avaliação | Mediana e percentil 90 entre iniciar e salvar, separando primeira consulta e retorno. Hipótese inicial de mediana inferior a 3 minutos, com revisão profissional incluída |
| Conclusão | Avaliações salvas ÷ iniciadas. Registrar motivos de abandono e número de casos |
| Repetição de foto | Sessões com nova tentativa ÷ sessões com captura. Revisar por dispositivo e motivo |
| Uso longitudinal | Pessoas reavaliadas com comparação aberta ÷ pessoas reavaliadas com duas sessões elegíveis |
| Utilidade do relatório | Profissionais que usaram o resumo na devolutiva ÷ profissionais que concluíram uma devolutiva |
| Interesse comercial | Profissionais que escolheriam um plano pago ÷ entrevistados. Registrar separadamente assinaturas efetivas |

Usar observação estruturada e contagens agregadas no piloto, sem instalar rastreadores. Registrar numerador, denominador, período e versão. Denominador zero significa dado indisponível. Problemas de mistura de pacientes, perda de sessão ou envio indevido bloqueiam a ampliação do piloto.

## Proposta de oferta para entrevistas

Começar comparando Pro individual e Clinic para equipes. Os demais planos servem para testar segmentação. Preços mensais em reais são hipóteses, sem cobrança ativada.

| Plano | Preço proposto | Benefício a testar |
|---|---:|---|
| Free | 0 | Demonstração com dados fictícios |
| Essential | 49,90 | Avaliação e histórico individual |
| Pro | 99,90 | Revisão manual, evolução e relatório com marca |
| Premium | 149,90 | Apresentação avançada e modelos de relatório |
| Clinic | 299,90 | Equipe, permissões e gestão da clínica |
| Enterprise | Sob consulta | Múltiplas unidades e suporte negociado |

Antes de vender, estimar custo de suporte, armazenamento, processamento, tributos e aquisição. A coordenação deve decidir sobre infraestrutura de autenticação separada, validar redirecionamentos de e-mail, revisar privacidade, LGPD, licenças e enquadramento regulatório conforme a finalidade declarada. Documentar retenção, exclusão, exportação e recuperação. Não reutilizar fotos ou anotações clínicas para treinamento sem autorização específica e revisão ética aplicável.

## Responsabilidades e entrega

Produto prioriza com profissionais. Engenharia implementa e registra testes. Coordenação científica decide sobre métodos e alegações. A coordenação do projeto decide sobre banco, implantação e oferta. Os responsáveis são funções propostas, sem atribuição nominal. Atualizar o andamento nas issues e registrar a versão entregue neste documento após a integração.

---

## Histórico técnico e trilha de pesquisa

Os registros abaixo descrevem o planejamento anterior. A numeração histórica é independente das versões PRO. Revalidar pendências antigas antes de executá-las.

Meta: app pronto para coleta piloto ao fim do Sprint 5 e validado ao fim do Sprint 6.

**Próximo passo da pesquisa**: coleta piloto (35 participantes, teste-reteste e marcação por 2 avaliadores), depois recalibração dos limiares e índices na parte de calibração e relato na parte de teste (ver `docs/PROTOCOLO_VALIDACAO.md`).

| Sprint | Tema | Situação |
|---|---|---|
| 0 | Protótipo: pontos faciais, 15 zonas, filtros de cor, detecção clássica | ✅ |
| 1 | Cor e pigmentos: correção de cor pela esclera, reflexo, melanina/hemoglobina (Tsumura), Hayashi, ITA°, escala pela íris | ✅ |
| 2 | Modo pesquisa com IA no navegador: SegFormer (pele), U-Net rugas (FFHQ-Wrinkle), U-Net acne (ACNE04/Acne04-v2) | ✅ |
| 3 | Captura padronizada: câmera com guia (distância, centralização, px/mm, pose, olhos, luz, reflexo, equilíbrio, foco) e captura automática; calibração por cartela de 24 cores (matriz 3×3, ΔE) ou cartão branco; detecção de rosto em duas passadas; foco e olhos na qualidade; tamanho das lesões em mm; protocolo de captura | ✅ |
| 4 | Acompanhamento: participantes por código, sessões salvas no navegador (IndexedDB) com foto corrigida, marcações, pontos e índices versionados; gráfico de evolução; comparação antes/depois alinhada pelos pontos estáveis (Umeyama) com variação por zona e avisos de comparabilidade; exportação CSV (formato longo), backup e restauração; esquema Supabase opcional (`supabase/schema.sql`); brilho relativo à pele e sem pixels estourados | ✅ |
| 5 | Dados para pesquisa: marcação por especialista (acne, manchas, cicatrizes, rugas) com avaliação cega por padrão e concordância imediata com o app e entre avaliadores; lesões e máscara de rugas guardadas na sessão; exportação de lesões em mm no sistema de coordenadas do rosto; modelo de TCLE; publicação na Vercel com acesso protegido (`vercel.json`) | ✅ |
| 6 | Validação: painel no app (pares de teste-reteste automáticos por participante e data; ICC(2,1), viés e MDC95; concordância app × avaliadores e entre avaliadores; kappa ponderado do Hayashi); a comparação antes/depois passa a usar a MDC95 medida; `tools/validacao.py` (IC95%, Bland-Altman, análise por zona, F1 de rugas) conferido com os valores publicados de Shrout & Fleiss; protocolo do estudo com cálculo amostral (`docs/PROTOCOLO_VALIDACAO.md`). **Ferramentas prontas; resultados dependem da coleta.** | 🟡 |
| 7 | Banco do estudo e anamnese: login do profissional (Supabase Auth); ficha do participante com identificação isolada (só o responsável vê; CPF validado; leitura auditada), TCLE com revogação, anamnese estruturada (fototipo de Fitzpatrick pontuado, sol e fotoproteção, maços-ano, saúde e medicamentos, rotina, Glogau, Fitzpatrick–Goldman, IGA), procedimentos prévios com datas; envio das métricas das sessões (sem fotos); RLS testada com profissional, outro profissional, coordenador e anônimo; visões de pesquisa sem identificação (`docs/ANAMNESE.md`) | ✅ |
| 8 | Nova interface (design em canvas): navegação por seções (menu lateral no computador, barra inferior no celular), visual clínico claro com fontes servidas pelo próprio app (Inter e IBM Plex Mono), índices em lista com barras, ficha em 5 etapas, anamnese em 6 blocos com resumo e fototipo ao vivo, acompanhamento com lista de participantes ao lado. Algoritmos e dados sem mudança (versão do algoritmo continua 0.7.0) | ✅ |
| 9 | Conta e administração: cadastro com e-mail já existente avisa para entrar ou redefinir a senha (o Supabase não envia e-mail nesse caso); volta do link de nova senha abre o formulário de senha; link expirado explicado; painel de administração para coordenador (indicadores, sessões por mês, pendências de TCLE/anamnese/sessão, profissionais e papéis, convites, participantes pelo código, auditoria, exportação CSV); coordenador principal definido no banco (`mdp_priv.mdp_admins`); cadastro no Auth liberado para e-mails convidados; **o app abre pela tela de entrada** e só libera as outras seções com conta e cadastro de profissional salvo (perfil guardado no aparelho para abrir sem internet depois do primeiro acesso) | ✅ |
| 10 | Cadastro aberto para divulgação: qualquer profissional com o link cria conta até o limite (500 contas, ajustável no painel); depois do limite ou com o cadastro fechado, só convites; vagas restantes na tela de criar conta; endereço principal da Vercel público (proteção mantida nas versões de teste) | ✅ |
| 11 | Pigmento e fototipo: aviso de índices de pigmento relativos na análise e no relatório; fototipo provável pela foto (ITA° da última sessão) como apoio na anamnese, com alerta quando diverge 2 ou mais classes do questionário; protocolo com os objetivos 4 (validade dos índices de pigmento contra Mexameter e colorímetro) e 5 (estimativa do fototipo e classificador próprio) | ✅ |
| 12 | Versão comercial para validação (sprint 1 da versão comercial): chave de modo Pesquisa/Comercial (`?modo=comercial`, guardada no aparelho; no comercial só a detecção clássica, sem os modelos de uso não comercial, com selo "Versão comercial · validação"); marca do profissional (clínica, contato, cor e logotipo, salvos no navegador, na tela Conta); relatório em PDF de uma avaliação (2 páginas: fotos, marcações, índices, zonas, qualidade) e de evolução entre duas sessões (fotos alinhadas, variação por índice e por zona com destaque pela MDC95), gerado no próprio navegador sem bibliotecas externas; comparação lado a lado no acompanhamento, além do deslizador | ✅ |

### Correções depois dos sprints

- **v0.7.0 — rugas** (teste do usuário: detecção fraca ou ausente). Conferido contra os rótulos manuais do FFHQ-Wrinkle (19 fotos da lista de teste oficial, imagens de 1024 px, tolerância de 3 px):

  | Detecção | Dice | Precisão | Sensibilidade |
  |---|---|---|---|
  | Clássica (filtro de Hessiana) | 0,21 | 25% | 51% |
  | IA v0.6.0 | 0,63 | 91% | 77% |
  | **IA v0.7.0** | **0,69** | **91%** | **90%** |

  Causas: a máscara de pele clássica (que tira sombras) cortava ~25% das rugas; a entrada do modelo usava a foto corrigida pela esclera em vez do preparo do treino. Correções: máscara das rugas pela pele do SegFormer, recorte direto da foto original com Shades-of-Gray (p = 6), IA rodando automaticamente após a análise (opção "Usar IA automaticamente"). Alternativas públicas testadas: U-Net ResNet50 de rmsandu (Hugging Face) Dice 0,54; modelo oficial dos autores do FFHQ-Wrinkle exige mapa de textura como 4º canal. `tools/avaliar_rugas_ffhq.py` reproduz a conferência (30 fotos: Dice 0,71).

### Pendências conhecidas

- **Versão comercial depende da detecção clássica de rugas (Dice 0,21)**: os modelos de IA atuais são de uso não comercial. Antes de vender, treinar ou licenciar modelos com dados de uso comercial (rugas e acne).
- O PDF é feito de imagens de página (texto não selecionável). Suficiente para a validação; trocar por texto real se os profissionais pedirem.

- Avaliação por fototipo em bases públicas (PAD-UFES-20 e SCIN): caderno `notebooks/01_avaliacao_fototipo.ipynb` pronto para rodar no Colab; resultados pendentes. Teste com dados simulados mostrou que a correção Shades-of-Gray (reserva do app sem cartela nem esclera) apaga a cor em fotos quase só de pele e derruba a sugestão de fototipo: conferir o efeito em fotos de rosto reais.
- Índices de pigmento (vermelhidão, manchas, ITA°) ainda sem validação em foto de celular: o app os apresenta como relativos. Validação contra Mexameter e colorímetro no objetivo 4 do protocolo; antes da coleta, criar a leitura do índice num círculo de 5 mm no ponto marcado (para comparar com as sondas).
- **E-mail de confirmação (bloqueia o cadastro aberto)**: o serviço de e-mail padrão do Supabase só entrega para membros da organização e poucas mensagens por hora. Antes de divulgar, configurar um provedor de e-mail próprio (SMTP) no Supabase.
- O banco é dividido com o app rodrigo-ai-os: contas do cadastro aberto também existem lá (as tabelas dele são por usuário, então ninguém vê dados de outro). Com o estudo crescendo, migrar o Mapa da Pele para um projeto Supabase próprio.
- `vercel.json` manda `noindex`: tirar quando a página do projeto for publicada para aparecer no Google.
- O app exige conta: dentro do visualizador de artifacts do Claude o banco não conecta, então lá aparece só a tela de entrada com o endereço da Vercel.
- Contagem clássica de acne instável: a mesma foto girada 6° e 5% mais clara passou de 7 para 20 lesões (teste sintético). Usar o modo IA para acne e medir a repetibilidade no Sprint 6.

- Índices 0–100 calibrados em poucas fotos; o índice de rugas pela IA satura (93/100) em rostos com muitas rugas: recalibrar com os dados da coleta.
- Detecção clássica de rugas é fraca (Dice 0,21) e marca barba e textura; serve só como alternativa quando a IA não roda.
- Correção de cor pela esclera clareia a pele em relação à cartela (teste sintético: ITA 70–74° pela esclera vs. 53–54° pela cartela). Em pesquisa, usar sempre a cartela.
- Limiares de foco (1,5 na análise; 60 no guia ao vivo) provisórios: calibrar com fotos reais.
- ICA de cromóforos cai para os vetores de referência em fotos de baixa resolução.
- Execução dentro do visualizador de artifacts do Claude ainda não confirmada para o modo IA; o banco do estudo só funciona pelo endereço da Vercel.
- Banco num projeto Supabase compartilhado que só aceita a conta do coordenador; para outros profissionais, liberar o cadastro (ou mover para projeto próprio, plano Pro). Links de confirmação e de nova senha voltam para o endereço configurado no Supabase (Auth → URL Configuration): incluir o endereço da Vercel.


### Piloto PRO documental — trilha segregada (25/12/2026)

- PRO 1.5 / piloto fictício: build independente, marcação, duas sessões, relatório e reset; PR #27 em rascunho, sem alteração de produção.
- PRO 1.5.1 / CI: Chromium mobile e desktop aprovados, evidências sintéticas e PDF (execução 51724960606).
- PRO 1.5.2 / compatibilidade: perfis emulados Pixel 7 e iPhone 13 (WebKit) mais regressão Chromium aprovados (execução [51733275338](https://github.com/Roplentz/mapa-da-pele/actions/runs/51733275338)). PDF headless em Chromium; impressão nativa iOS e Android, acessibilidade física e homologação integral permanecem pendentes. Ver `docs/PILOTO_DOCUMENTAL.md`.
- Próximo gate: revisão de ativos/licenças, finalidade e privacidade (#25), dispositivos físicos e autorização expressa. Não cobrar, publicar ou coletar dados reais até liberação.

- PRO 1.5.3 / demonstração portátil: [CI 51786713376](https://github.com/Roplentz/mapa-da-pele/actions/runs/51786713376) aprovada; artefato HTML independente com SHA-256, somente caso fictício. Sem deploy público. Testes físicos Android/iOS continuam pendentes e #25 permanece aberto.
