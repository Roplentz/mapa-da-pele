# Mapa da Pele — instruções para agentes de código (Codex e outros)

Este arquivo tem as mesmas regras do `CLAUDE.md`. Se mudar uma regra, mude nos dois.

## O projeto

App web de análise da pele do rosto por foto, para profissionais de saúde e estética. É um único arquivo, `app/index.html` (HTML, CSS e JavaScript em módulo, sem framework e sem etapa de compilação). Coordenador: Prof. Dr. Rodrigo Plentz.

- Idioma: português do Brasil em textos da interface, comentários, documentação, mensagens de commit e descrições de pull request.
- Dependências e modelos são gerados por `tools/build_app.py` e **não vão para o git** (ver `.gitignore`).
- Fotos nunca saem do aparelho nem vão para o banco. Não crie nenhum envio de imagem para servidor.
- A página não acessa a internet, com duas exceções: o banco do estudo no Supabase (login, cadastro, anamnese e envio de métricas) e o backup no Google Drive do profissional (`accounts.google.com` e `www.googleapis.com`, escopo `drive.file`, só depois que ele conecta a própria conta; ver `docs/BACKUP-DRIVE.md`). Não adicione CDN, fontes externas, analytics nem bibliotecas carregadas da rede.

## O que você NÃO pode fazer

- **Não mexa no banco de dados.** Nada de criar ou alterar tabelas, funções, políticas (RLS), gatilhos, permissões ou migrações em `supabase/`. O projeto Supabase é dividido com outro app; mudanças no banco são feitas só pelo coordenador. Se uma tarefa exigir mudança no banco, pare e descreva o que seria preciso no pull request.
- Não coloque chaves, senhas ou tokens no código. A chave pública (publishable) que já está no app é a única permitida.
- Não mude a análise da imagem (detecção, índices, limiares) sem a tarefa pedir. Se mudar, aumente `ALG_VERSION` e atualize `docs/METODOS.md`.
- Não remova os avisos de que os índices são relativos e não são diagnóstico, nem os avisos de uso não comercial dos modelos de IA do modo pesquisa.
- Não faça push direto na `main`: cada push na `main` publica o app para os profissionais (deploy na Vercel). Trabalhe num branch e abra um pull request.

## Como o app está organizado

- Seções por `data-grp` (`analise`, `captura`, `acomp`, `ficha`, `conta`, `admin`), trocadas por `go(sec)`.
- A primeira tela é entrar/criar conta (`body[data-auth]`, `portao()`); sem conta e cadastro de profissional, `go()` volta para `conta`.
- Paleta e fontes em `:root`; fontes em `app/fonts/` (geradas pelo build). Visual de referência: claro, clínico, fonte Inter, cor principal `#0E5A64`.
- Modo de uso: `MODO` (`'pesquisa'` ou `'comercial'`), vindo de `?modo=` e guardado em `localStorage` (`mdp-modo`). No comercial só roda a detecção clássica; elementos só de pesquisa levam a classe `so-pesquisa`, e os só do comercial, `so-comercial`.
- Sessões ficam no navegador (IndexedDB `mapa-da-pele`: `participants` e `sessions`).
- Relatório em PDF montado no navegador (`relAvaliacao`, `relEvolucao`, `montarPDF`; páginas desenhadas em canvas e gravadas como JPEG). Marca do profissional em `localStorage` (`mdp-marca`).
- Conferência da captura (PRO 1.2): limites em `CAPTURA`, versionados e gravados em `captura` na sessão. Mudar um limite exige nova versão e registro em `docs/METODOS.md`.
- Identificação de participantes (nome, CPF, contatos) só em `mdp_participantes_identificacao`, lida apenas via `mdp_ler_identificacao` (que registra auditoria).
- O app tem que funcionar no celular (390 px de largura) e no computador. Botões com pelo menos 44 px de altura.

## Como montar e testar

```bash
pip install playwright && python3 -m playwright install chromium
python3 tools/build_app.py            # sem --ai já basta para o modo comercial
python3 tests/ui/teste_basico.py      # banco simulado, sem internet
python3 tests/ui/teste_basico.py --foto rosto.jpg   # com uma foto frontal autorizada: análise, sessões e PDFs
```

O teste troca `app/supabase.js` pelo banco simulado `tests/ui/mock_supabase.js` numa pasta temporária. Todo pull request deve rodar o teste sem falhas. Se a tarefa criar uma tela ou botão novo, acrescente a conferência no teste.

Para conferir visualmente, use as capturas de tela que o teste grava na pasta de saída (computador e celular).

## Ao terminar uma tarefa

- Atualize `docs/ROADMAP.md` quando fechar um sprint, e `docs/METODOS.md` se mudar parâmetros.
- No pull request: o que mudou, como testou, capturas de tela (computador e celular) e o que ficou de fora.
- Lista de tarefas prontas para fazer: `docs/TAREFAS_CODEX.md`.
