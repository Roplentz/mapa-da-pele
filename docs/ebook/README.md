# E-book "Mapa da Pele"

Guia do app, da avaliação da pele e da inteligência artificial — Prof. Dr. Rodrigo Plentz (dezembro de 2026).

- `Mapa da Pele - Prof Dr Rodrigo Plentz.pdf`: versão paginada (A4, 37 páginas) com capa, sumário, lista de abreviaturas, apresentação, 9 capítulos, glossário, referências e índice remissivo com páginas.
- Texto-fonte editável: documento do Claude <https://claude.ai/artifact/9xKpgM3Sy5CBPt34NwTWwJ>.

## Como gerar de novo

1. Exporte o documento em HTML e as figuras (PNG, na ordem em que aparecem; a primeira é a da capa) para uma pasta de trabalho.
2. `python3 tools/ebook/montar_html.py` monta o HTML paginado (capa, sumário, aberturas de capítulo, figuras numeradas).
3. `python3 tools/ebook/gerar_pdf.py` renderiza com WeasyPrint em duas passagens: a primeira acha as páginas de cada termo, a segunda escreve o índice remissivo.

Os scripts usam caminhos fixos em `/tmp/out/`; ajuste-os antes de rodar em outra máquina. Requer `weasyprint`, `beautifulsoup4` e `pdftotext` (poppler).
