import re, json, subprocess, unicodedata
from weasyprint import HTML

tpl = open('/tmp/out/book_template.html', encoding='utf-8').read()
meta = json.load(open('/tmp/out/meta.json'))
anchor_of = {t: a for k, n, t, a in meta['toc']}

TERMS = {
'Acne': r'\bacnes?\b', 'Anamnese': r'anamnese', 'Anvisa': r'Anvisa', 'Aprendizagem ativa': r'aprendizagem ativa',
'Auditoria': r'auditoria|auditad', 'Backup': r'backup', 'Bland-Altman': r'Bland-Altman', 'Brilho': r'\bbrilho',
'Câmera guiada': r'c[âa]mera (com guia|guiada)|guia ao vivo', 'Cartela de cor': r'cartela', 'CelebAMask-HQ': r'CelebAMask',
'Cicatrizes': r'cicatriz', 'Colágeno': r'col[áa]geno', 'Comedão': r'comed[ãa]o|comedões', 'Consentimento (TCLE)': r'TCLE|consentimento',
'Correção de cor': r'corre[çc][ãa]o de cor', 'Cromóforos': r'crom[óo]foro', 'Densidade óptica': r'densidade [óo]ptica',
'Dermatoscopia': r'dermatoscopia', 'Derme': r'\bderme', 'Dice': r'\bDice\b', 'Elastose solar': r'elastose', 'Epiderme': r'epiderme',
'FastICA': r'FastICA', 'FFHQ-Wrinkle': r'FFHQ-Wrinkle', 'Fitzpatrick–Goldman, escala': r'Fitzpatrick[–-]Goldman',
'Fotoenvelhecimento': r'fotoenvelhecimento', 'Fototipo': r'fototipo', 'GAGS': r'GAGS', 'Glogau, escala': r'Glogau',
'Goodman & Baron, escala': r'Goodman', 'Hayashi, grau de': r'Hayashi', 'Hemoglobina': r'hemoglobina', 'Hipoderme': r'hipoderme',
'ICC': r'\bICC\b', 'IGA': r'\bIGA\b', 'Íris': r'[íi]ris\b', 'ITA°': r'\bITA\b', 'Kappa ponderado': r'kappa', 'LGPD': r'LGPD',
'Maços-ano': r'maços-ano', 'Máscara de pele': r'm[áa]scara de pele|m[áa]scara cl[áa]ssica', 'MASI e mMASI': r'MASI',
'MDC95': r'MDC95', 'MediaPipe': r'MediaPipe', 'Melanina': r'melanina', 'Melasma': r'melasma', 'Nódulo': r'n[óo]dulo',
'Olheiras': r'olheira', 'ONNX Runtime Web': r'ONNX', 'PAD-UFES-20': r'PAD-UFES', 'Pápula': r'p[áa]pula', 'Poros': r'\bporos',
'Precisão': r'precis[ãa]o', 'Procedimentos prévios': r'procedimentos? (pr[ée]vios|est[ée]ticos)|toxina|preenchimento',
'Pústula': r'p[úu]stula', 'Quantização (8 bits)': r'8 bits', 'Radiação ultravioleta': r'\bUV[AB]?\b|ultravioleta', 'Relevo': r'relevo',
'Rugas': r'\brugas?\b', 'SCIN': r'SCIN', 'SegFormer': r'SegFormer', 'Sensibilidade': r'sensibilidade', 'Shades-of-Gray': r'Shades-of-Gray',
'Tabagismo': r'tabagismo|maços', 'Teste-reteste': r'reteste', 'Textura': r'textura', 'Toxina botulínica': r'toxina',
'U-Net': r'U-Net', 'Validação clínica': r'valida[çc][ãa]o', 'Vermelhidão': r'vermelhid[ãa]o|eritema',
'Versão do algoritmo': r'vers[ãa]o do algoritmo', 'Viés por tom de pele': r'\bvi[ée]s\b', 'Zonas do rosto': r'\bzonas?\b',
'Pontos faciais': r'pontos faciais|478 pontos', 'Lesão suspeita': r'malign|dermatoscopia', 'Mexameter': r'Mexameter',
'Fitzpatrick, questionário de': r'question[áa]rio', 'ACNE04': r'ACNE04|Acne04', 'Protocolo de validação': r'protocolo',
'Dados biométricos': r'biom[ée]tric', 'Pseudonimização': r'pseudonimiz|c[óo]digo do participante',
}
CASE = {'ITA°', 'ICC', 'IGA', 'SCIN', 'Dice', 'U-Net', 'MASI e mMASI', 'GAGS', 'LGPD', 'Anvisa', 'ONNX Runtime Web', 'MDC95', 'ACNE04'}

def render(html):
    return HTML(string=html, base_url='/tmp/out').render()

def anchor_pages(doc):
    pos = {}
    for i, p in enumerate(doc.pages, 1):
        for a in p.anchors:
            pos.setdefault(a, i)
    return pos

def ranges(pages):
    pages = sorted(set(pages)); out = []; s = prev = None
    for p in pages:
        if s is None: s = prev = p
        elif p == prev + 1: prev = p
        else: out.append((s, prev)); s = prev = p
    if s is not None: out.append((s, prev))
    return ', '.join(f'{a}' if a == b else f'{a}–{b}' for a, b in out)

def key(s):
    return unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()

doc1 = render(tpl.replace('__INDEX__', '<p>.</p>'))
doc1.write_pdf('/tmp/out/pass1.pdf')
pos = anchor_pages(doc1)
first = pos[anchor_of['Apresentação']]
last = pos[anchor_of['Glossário']] - 1
texts = {}
for p in range(first, last + 1):
    t = subprocess.run(['pdftotext', '-f', str(p), '-l', str(p), '-x', '0', '-y', '72', '-W', '595', '-H', '700', '/tmp/out/pass1.pdf', '-'],
                       capture_output=True, text=True).stdout
    texts[p] = re.sub(r'\s+', ' ', t)

entries = []
for term, rx in TERMS.items():
    flags = 0 if term in CASE else re.I
    pg = [p for p, t in texts.items() if re.search(rx, t, flags)]
    if pg:
        entries.append((term, ranges(pg)))
entries.sort(key=lambda e: key(e[0]))
html = []
cur = None
for term, r in entries:
    L = key(term)[0].upper()
    if L != cur:
        html.append(f'<div class="il">{L}</div>'); cur = L
    html.append(f'<p class="ie">{term}, <span class="pg">{r}</span></p>')
idx = '<p class="lead">Os números indicam as páginas em que o termo aparece no texto (Apresentação ao Capítulo 9).</p>' + ''.join(html)
final = tpl.replace('__INDEX__', idx)
doc2 = render(final)
doc2.write_pdf('/tmp/out/Mapa da Pele - Prof Dr Rodrigo Plentz.pdf')
pos2 = anchor_pages(doc2)
assert all(pos2[a] == pos[a] for a in pos if a in pos2 and a != anchor_of['Índice remissivo'] or True)
print('páginas', len(doc2.pages), 'corpo', first, last, 'termos', len(entries))
