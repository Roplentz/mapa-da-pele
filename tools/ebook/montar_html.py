import re, sys, json, subprocess
from bs4 import BeautifulSoup
from weasyprint import HTML

src = open('/tmp/out/doc.html', encoding='utf-8').read()
soup = BeautifulSoup(src, 'html.parser')

# remove hr and the toc placeholder
for hr in soup.find_all('hr'):
    hr.decompose()
for pre in soup.find_all('pre'):
    code = pre.find('code')
    cls = ' '.join(code.get('class', [])) if code else ''
    if 'language-toc' in cls:
        pre.decompose()
    elif 'language-latex' in cls:
        tex = code.get_text()
        if 'ITA' in tex:
            html = ('<div class="formula">ITA° = arctan '
                    '<span class="frac"><span class="num">L* − 50</span><span class="den">b*</span></span>'
                    ' × <span class="frac"><span class="num">180</span><span class="den">π</span></span></div>')
        else:
            html = ('<div class="formula">maços-ano = '
                    '<span class="frac"><span class="num">cigarros por dia</span><span class="den">20</span></span>'
                    ' × anos fumando</div>')
        pre.replace_with(BeautifulSoup(html, 'html.parser'))

# figures -> images
figs = soup.find_all('figure')
fignum = 0
for i, f in enumerate(figs):
    img = soup.new_tag('img', src=f'/tmp/out/fig-{i:03d}.png')
    cap = f.find('figcaption')
    captxt = cap.get_text() if cap else ''
    f.clear()
    f.append(img)
    if i == 0:
        f['class'] = 'coverfig'
    else:
        fignum += 1
        fc = soup.new_tag('figcaption')
        b = soup.new_tag('b'); b.string = f'Figura {fignum}. '
        fc.append(b)
        fc.append(captxt[:1].upper() + captxt[1:] + '.')
        f.append(fc)

# --- cover: first h1 + 4 following blocks
h1 = soup.find('h1')
cover_nodes = [h1]
n = h1
while len(cover_nodes) < 5:
    n = n.find_next_sibling()
    cover_nodes.append(n)
subtitle, coverfig, author, place = cover_nodes[1:]
cover = BeautifulSoup(f'''<section class="cover">
<div class="kicker">Guia do app, da avaliação da pele e da inteligência artificial</div>
<h1 class="ctitle">Mapa da Pele</h1>
<div class="cimg"><img src="/tmp/out/fig-000.png"></div>
<div class="cauthor">Prof. Dr. Rodrigo Plentz</div>
<div class="cplace">Porto Alegre · 2026</div>
</section>''', 'html.parser')
h1.insert_before(cover)
for x in cover_nodes:
    x.decompose()

# --- headings: anchors, chapter openers, toc entries
toc = []
sec_anchor = {}  # label -> anchor
ci = 0
for h in soup.find_all(['h2', 'h3']):
    t = h.get_text().strip()
    ci += 1
    aid = f's{ci}'
    h.attrs = {'id': aid}
    if h.name == 'h2':
        m = re.match(r'Capítulo (\d+) — (.*)', t)
        wrap = soup.new_tag('div', attrs={'class': 'opener'})
        if m:
            lab = soup.new_tag('div', attrs={'class': 'chapnum'}); lab.string = f'Capítulo {m.group(1)}'
            h.string = m.group(2)
            h['data-run'] = f'{m.group(1)}  ·  {m.group(2)}'
            toc.append(('chap', m.group(1), m.group(2), aid))
            sec_anchor[m.group(1)] = aid
            h.wrap(wrap); h.insert_before(lab)
        else:
            h['data-run'] = t
            h.wrap(wrap)
            toc.append(('part', '', t, aid))
        h['class'] = 'ch'
    else:
        m = re.match(r'(\d+\.\d+) (.*)', t)
        if m:
            sec_anchor[m.group(1)] = aid
            toc.append(('sec', m.group(1), m.group(2), aid))
            h.clear()
            sp = soup.new_tag('span', attrs={'class': 'secn'}); sp.string = m.group(1)
            h.append(sp); h.append(' ' + m.group(2))
        else:
            toc.append(('sec', '', t, aid))

# --- sumário content (h2 Sumário exists)
sumh = soup.find(id=[a for k, n_, t, a in toc if t == 'Sumário'][0])
items = []
for kind, num, title, aid in toc:
    if title == 'Sumário':
        continue
    if kind == 'chap':
        items.append(f'<li class="t-chap"><a href="#{aid}"><span class="tn">{num}</span>{title}</a></li>')
    elif kind == 'part':
        items.append(f'<li class="t-part"><a href="#{aid}">{title}</a></li>')
    else:
        items.append(f'<li class="t-sec"><a href="#{aid}"><span class="tn">{num}</span>{title}</a></li>')
sumh.parent.insert_after(BeautifulSoup('<ul class="toc">' + ''.join(items) + '</ul>', 'html.parser'))

# --- índice remissivo: replace existing body with placeholder list
idxh = soup.find(id=[a for k, n_, t, a in toc if t == 'Índice remissivo'][0])
idx_open = idxh.parent
for sib in list(idx_open.find_next_siblings()):
    sib.decompose()
idx_open.insert_after(BeautifulSoup('<div id="idxbody" class="index">__INDEX__</div>', 'html.parser'))

CSS = r'''
@page { size: A4; margin: 24mm 22mm 24mm 24mm;
  @top-right { content: string(run); font: 8pt "Inter"; color: #7a8790; letter-spacing: .02em; }
  @bottom-center { content: counter(page); font: 9pt "Inter"; color: #4a5560; } }
@page cover { margin: 0; @top-right { content: none } @bottom-center { content: none } }
@page opener { @top-right { content: none } }
@page front { @top-right { content: none } }
html { font-family: "Lora", serif; font-size: 10.4pt; line-height: 1.55; color: #1d252c; }
body { margin: 0; }
p { margin: 0 0 .65em; orphans: 3; widows: 3; text-align: justify; hyphens: none; }
a { color: inherit; text-decoration: none; }
b, strong { font-weight: 700; }
.cover { page: cover; height: 297mm; box-sizing: border-box; padding: 34mm 24mm 22mm; position: relative;
  background: #ffffff; break-after: page; }
.cover::before { content: ""; position: absolute; left: 0; top: 0; width: 100%; height: 9mm; background: #0f5e63; } .cover::after { content: ""; position: absolute; left: 24mm; right: 24mm; bottom: 46mm; height: 0; border-top: 1pt solid #0f5e63; }
.kicker { font: 600 10pt "Inter"; color: #0f5e63; letter-spacing: .08em; text-transform: uppercase; }
.ctitle { font: 800 46pt/1.05 "Inter"; margin: 6mm 0 0; color: #0e1a21; letter-spacing: -.01em; }
.cimg { margin: 16mm -6mm 0; } .cimg img { width: 100%; }
.cauthor { position: absolute; left: 24mm; bottom: 34mm; font: 700 15pt "Inter"; color: #0e1a21; }
.cplace { position: absolute; left: 24mm; bottom: 26mm; font: 400 10.5pt "Inter"; color: #4a5560; }
.opener { break-before: page; page: opener; margin: 18mm 0 10mm; }
.chapnum { font: 600 10pt "Inter"; color: #0f5e63; letter-spacing: .1em; text-transform: uppercase; margin-bottom: 3mm; }
h2.ch { font: 700 24pt/1.15 "Inter"; color: #0e1a21; margin: 0; padding-bottom: 5mm; border-bottom: 1.2pt solid #0f5e63;
  string-set: run attr(data-run); }
#s1 { }
h3 { font: 700 12.5pt/1.3 "Inter"; color: #0e1a21; margin: 1.4em 0 .5em; break-after: avoid; }
h3 .secn { color: #0f5e63; margin-right: .35em; }
ul, ol { margin: 0 0 .8em; padding-left: 1.3em; } li { margin: .15em 0; } li p { margin: 0; text-align: left; }
table { width: 100%; border-collapse: collapse; margin: .6em 0 1.1em; font: 8.6pt/1.4 "Inter"; break-inside: auto; }
thead { display: table-header-group; }
th { text-align: left; font-weight: 600; background: #e7eff0; color: #0e1a21; padding: 5px 7px; border-bottom: 1pt solid #0f5e63; }
td { padding: 5px 7px; border-bottom: .5pt solid #d5dde0; vertical-align: top; }
tr { break-inside: avoid; }
figure { margin: 1em 0 1.1em; break-inside: avoid; text-align: center; }
figure img { width: 100%; }
figcaption { font: 8.6pt/1.4 "Inter"; color: #4a5560; text-align: left; margin-top: 2mm; }
figcaption b { color: #0f5e63; }
.formula { text-align: center; margin: .8em 0 1em; font-size: 11.5pt; font-style: italic; }
.frac { display: inline-block; vertical-align: middle; text-align: center; margin: 0 .2em; }
.frac .num { display: block; border-bottom: .8pt solid #1d252c; padding: 0 .3em; }
.frac .den { display: block; padding: 0 .3em; }
code { font-family: "DejaVu Sans Mono"; font-size: 8.8pt; }
.toc { list-style: none; padding: 0; margin: 4mm 0 0; font-family: "Inter"; }
.toc li { margin: 0; }
.toc a::after { content: leader('. ') target-counter(attr(href), page); color: #4a5560; }
.t-chap { font: 600 10.5pt "Inter"; margin-top: 3.2mm !important; }
.t-part { font: 600 10.5pt "Inter"; margin-top: 3.2mm !important; }
.t-sec { font: 400 9.2pt "Inter"; padding-left: 9mm; color: #2c363e; }
.tn { display: inline-block; width: 9mm; color: #0f5e63; }
.t-sec .tn { width: 9mm; }
.index { columns: 2; column-gap: 9mm; font: 8.8pt/1.45 "Inter"; margin-top: 4mm; }
.index p.ie { margin: 0 0 .25em; text-align: left; padding-left: 4mm; text-indent: -4mm; break-inside: avoid; }
.index .il { font: 700 11pt "Inter"; color: #0f5e63; margin: 3mm 0 1mm; break-after: avoid; }
.index .pg { color: #4a5560; }
.lead { text-align: left; font-size: 9pt; color: #4a5560; font-family: "Inter"; }
'''
html_doc = '<html lang="pt-BR"><head><meta charset="utf-8"><style>' + CSS + '</style></head><body>' + str(soup) + '</body></html>'
open('/tmp/out/book_template.html', 'w', encoding='utf-8').write(html_doc)
json.dump({'toc': toc, 'sec_anchor': sec_anchor}, open('/tmp/out/meta.json', 'w'), ensure_ascii=False)
print('ok', fignum, 'figuras', len(toc), 'títulos')
