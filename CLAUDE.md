# Mapa da Pele — guia para o Claude

- Idioma: português do Brasil em código de interface, comentários e documentação.
- O app é um único `app/index.html`; dependências e modelos são gerados por `tools/build_app.py` (não versionar arquivos gerados).
- Publicado como artifact do Claude (slug c62e0d8f-62b7-4222-aee0-479381d61c70): publique os arquivos de `app/` com caminhos relativos iguais. O host só serve extensões conhecidas, por isso modelos binários viram módulos .js com base64 (máx. 32 MiB por arquivo, 64 MiB por publicação).
- Sem rede externa na página, com uma exceção: o banco do estudo no Supabase (cadastro, anamnese e envio de métricas), usado só depois do login. Todo o resto carrega de arquivos próprios. Câmera e banco não funcionam dentro do visualizador de artifacts.
- Banco: projeto Supabase compartilhado `rodrigo-ai-os` (ref ndjpkfeuwpvwrkdcnjyv). Tudo do app usa o prefixo `mdp_` (funções auxiliares da RLS no esquema `mdp_priv`). Nunca altere objetos sem esse prefixo nem permissões globais do esquema `public`. Migrações em `supabase/migrations/`: teste antes num Postgres local (PGlite) e confira `get_advisors`. O projeto só aceita a conta auth de plentz.rodrigo@gmail.com (gatilho `private.enforce_owner_only_auth_user` do outro app).
- Identificação (nome, CPF, contatos) fica só em `mdp_participantes_identificacao`, lida pelo app apenas via `mdp_ler_identificacao` (registra auditoria). Fotos nunca vão para o banco.
- Interface: seções por `data-grp` (analise, captura, acomp, ficha, conta) trocadas por `go(sec)`; paleta e fontes em `:root` (fontes em `app/fonts/`, geradas pelo build). Design de referência: canvas "Mapa da Pele — novo design" (artifact dc8f55c7-a2c8-474a-b23b-9e571961582c). `ALG_VERSION` só muda quando a análise muda.
- Atualize `docs/ROADMAP.md` ao fechar um sprint e `docs/METODOS.md` ao mudar parâmetros.
- Modelos do modo pesquisa são de uso não comercial: manter os avisos na interface e no relatório.
- Publicado também na Vercel (equipe FisioAchei, projeto `mapa-da-pele`, https://mapa-da-pele-fisio-achei.vercel.app) com Vercel Authentication em todos os endereços. Cada push na `main` gera um novo deploy (o build roda `tools/build_app.py --ai`). Lá a câmera com guia funciona; os dados ficam no navegador de cada origem (use o backup para levar sessões entre o artifact e a Vercel).
