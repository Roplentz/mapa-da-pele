# Mapa da Pele — guia para o Claude

- Idioma: português do Brasil em código de interface, comentários e documentação.
- O app é um único `app/index.html`; dependências e modelos são gerados por `tools/build_app.py` (não versionar arquivos gerados).
- Publicado como artifact do Claude (slug c62e0d8f-62b7-4222-aee0-479381d61c70): publique os arquivos de `app/` com caminhos relativos iguais. O host só serve extensões conhecidas, por isso modelos binários viram módulos .js com base64 (máx. 32 MiB por arquivo, 64 MiB por publicação).
- Sem rede externa na página: tudo carrega de arquivos próprios. Câmera não funciona dentro do visualizador de artifacts.
- Atualize `docs/ROADMAP.md` ao fechar um sprint e `docs/METODOS.md` ao mudar parâmetros.
- Modelos do modo pesquisa são de uso não comercial: manter os avisos na interface e no relatório.
- Publicado também na Vercel (equipe FisioAchei, projeto `mapa-da-pele`, https://mapa-da-pele-fisio-achei.vercel.app) com Vercel Authentication em todos os endereços. Cada push na `main` gera um novo deploy (o build roda `tools/build_app.py --ai`). Lá a câmera com guia funciona; os dados ficam no navegador de cada origem (use o backup para levar sessões entre o artifact e a Vercel).
