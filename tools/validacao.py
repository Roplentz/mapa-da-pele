#!/usr/bin/env python3
"""Análise de validação do Mapa da Pele a partir do backup completo exportado pelo app.

Uso:
    python3 tools/validacao.py mapa-da-pele-backup-AAAA-MM-DD.json [--saida pasta]

Calcula:
  1. Repetibilidade (teste-reteste): pares de sessões do mesmo participante na mesma data.
     ICC(2,1) de concordância absoluta com IC95% (McGraw & Wong, 1996), ICC(3,1), viés,
     limites de concordância de Bland-Altman, EPM (SEM) e mínima diferença detectável (MDC95).
  2. Concordância app × avaliadores e entre avaliadores (sessões marcadas no app):
     lesões pareadas a até 2 mm (sensibilidade, precisão, F1 agregados), ICC(2,1) das contagens
     por sessão, kappa ponderado quadrático do grau de Hayashi e F1 das rugas com tolerância de 1 mm.

Saída: relatorio_validacao.md, tabelas .csv e gráficos de Bland-Altman .png.
Requisitos: numpy, scipy, matplotlib, pillow.
"""
import argparse, base64, csv, io, json, math, os, sys
from collections import defaultdict
import numpy as np
from scipy import stats, ndimage
from PIL import Image, ImageDraw

METRICAS = [("wr", "Linhas e rugas"), ("red", "Vermelhidão"), ("pg", "Manchas"), ("tex", "Textura"), ("sh", "Brilho")]
CONTAGENS = [("acne", "Lesões de acne"), ("spots", "Manchas localizadas"), ("scars", "Relevo/cicatrizes")]
TIPOS = [("acne", "acne"), ("mancha", "mancha"), ("cicatriz", "relevo")]  # (avaliador, app)


# ---------------------------------------------------------------- estatística
def icc(Y, alpha=0.05):
    """Y: matriz n×k. Retorna ICC(2,1) com IC95% e ICC(3,1)."""
    Y = np.asarray(Y, float)
    n, k = Y.shape
    if n < 3:
        return None
    gm = Y.mean()
    ssr = k * ((Y.mean(1) - gm) ** 2).sum()
    ssc = n * ((Y.mean(0) - gm) ** 2).sum()
    sst = ((Y - gm) ** 2).sum()
    sse = sst - ssr - ssc
    msr, msc, mse = ssr / (n - 1), ssc / (k - 1), sse / ((n - 1) * (k - 1))
    den = msr + (k - 1) * mse + k * (msc - mse) / n
    if den <= 0:
        return None
    icc2 = (msr - mse) / den
    icc3 = (msr - mse) / (msr + (k - 1) * mse) if msr + (k - 1) * mse > 0 else float("nan")
    lo = hi = float("nan")
    if 0 < icc2 < 1 and mse > 0:
        a = k * icc2 / (n * (1 - icc2))
        b = 1 + k * icc2 * (n - 1) / (n * (1 - icc2))
        v = (a * msc + b * mse) ** 2 / ((a * msc) ** 2 / (k - 1) + (b * mse) ** 2 / ((n - 1) * (k - 1)))
        fl, fu = stats.f.ppf(1 - alpha / 2, n - 1, v), stats.f.ppf(1 - alpha / 2, v, n - 1)
        lo = n * (msr - fl * mse) / (fl * (k * msc + (k * n - k - n) * mse) + n * msr)
        hi = n * (fu * msr - mse) / (k * msc + (k * n - k - n) * mse + n * fu * msr)
    return {"n": n, "icc21": icc2, "lo": lo, "hi": hi, "icc31": icc3}


def bland_altman(a, b):
    d = np.asarray(b, float) - np.asarray(a, float)
    sd = d.std(ddof=1) if len(d) > 1 else float("nan")
    return {"vies": d.mean(), "dp": sd, "loa_inf": d.mean() - 1.96 * sd, "loa_sup": d.mean() + 1.96 * sd,
            "sem": sd / math.sqrt(2), "mdc95": 1.96 * sd}


def kappa_quadratico(a, b, cats=5):
    O = np.zeros((cats, cats))
    for x, y in zip(a, b):
        O[int(x), int(y)] += 1
    n = O.sum()
    if n == 0:
        return float("nan")
    W = np.array([[(i - j) ** 2 for j in range(cats)] for i in range(cats)]) / (cats - 1) ** 2
    E = np.outer(O.sum(1), O.sum(0)) / n
    den = (W * E).sum()
    return 1 - (W * O).sum() / den if den > 0 else float("nan")


def classifica_icc(v):
    # Koo & Li (2016)
    if v is None or math.isnan(v):
        return "–"
    return "excelente" if v >= .9 else "boa" if v >= .75 else "moderada" if v >= .5 else "ruim"


# ---------------------------------------------------------------- geometria
def eixos(s):
    a, b = s["lm"][33], s["lm"][263]
    O = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    ex = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    return O, ex


def hemiface(s, x, y):
    O, ex = eixos(s)
    return 0 if (x - O[0]) * ex[0] + (y - O[1]) * ex[1] < 0 else 1


def hayashi(n, ia):
    cuts = [13, 69, 121] if ia else [5, 20, 50]
    return 0 if n <= 0 else 1 + sum(n > t for t in cuts)


def lesoes_app(s, tipo_app):
    return [(l["x"], l["y"], l["dmm"] / 2 * s["pxmm"]) for l in s.get("lesoes", []) if l["tipo"] == tipo_app]


def lesoes_av(s, av, tipo):
    return [(l["x"], l["y"], l["r"]) for l in s["anotacoes"][av].get("lesoes", []) if l["tipo"] == tipo]


def pareia(G, P, tol):
    pares = sorted((math.hypot(g[0] - p[0], g[1] - p[1]), i, j) for i, g in enumerate(G) for j, p in enumerate(P)
                   if math.hypot(g[0] - p[0], g[1] - p[1]) <= max(tol, g[2] + p[2]))
    ug, up, tp = set(), set(), 0
    for _, i, j in pares:
        if i in ug or j in up:
            continue
        ug.add(i); up.add(j); tp += 1
    return tp


def mascara_tracos(W, H, rugas, largura):
    im = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(im)
    for p in rugas:
        if len(p) > 1:
            dr.line([tuple(q) for q in p], fill=255, width=max(1, int(round(largura))), joint="curve")
    return np.asarray(im) > 0


def mascara_png(b64, W, H):
    im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA").resize((W, H))
    return np.asarray(im)[..., 3] > 60


def f1_linhas(a, b, tol_px):
    if not a.any() and not b.any():
        return None
    da = ndimage.distance_transform_edt(~a) if a.any() else np.full(a.shape, np.inf)
    db = ndimage.distance_transform_edt(~b) if b.any() else np.full(b.shape, np.inf)
    R = (db[a] <= tol_px).mean() if a.any() else 0.0
    P = (da[b] <= tol_px).mean() if b.any() else 0.0
    return 2 * P * R / (P + R) if P + R > 0 else 0.0


# ---------------------------------------------------------------- análise
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("backup")
    ap.add_argument("--saida", default="validacao")
    args = ap.parse_args()
    dados = json.load(open(args.backup, encoding="utf-8"))
    if dados.get("app") != "mapa-da-pele":
        sys.exit("O arquivo não é um backup do Mapa da Pele.")
    S = sorted(dados["sessions"], key=lambda s: (s["code"], s["data"], s["criadoEm"]))
    os.makedirs(args.saida, exist_ok=True)
    R = ["# Relatório de validação — Mapa da Pele", "",
         f"Backup exportado em {dados.get('exportadoEm', '?')}; {len(S)} sessões de {len({s['code'] for s in S})} participantes.", ""]

    # 1. teste-reteste
    grupos = defaultdict(list)
    for s in S:
        grupos[(s["code"], s["data"])].append(s)
    pares = [g[:2] for g in grupos.values() if len(g) >= 2]
    R += ["## 1. Repetibilidade (teste-reteste)", "",
          f"Pares: {len(pares)} (duas sessões do mesmo participante na mesma data; a primeira e a segunda gravadas).", ""]
    misto = [p for p in pares if p[0]["deteccao"] != p[1]["deteccao"] or p[0]["versao"] != p[1]["versao"]]
    if misto:
        R += [f"Atenção: {len(misto)} pares misturam detecção ou versão do algoritmo.", ""]
    linhas = []
    if len(pares) >= 3:
        R += ["| Medida | n | ICC(2,1) [IC95%] | Classificação | ICC(3,1) | Viés | LoA | EPM | MDC95 |", "|---|---|---|---|---|---|---|---|---|"]
        itens = [(k, n, lambda s, k=k: s["G"][k]) for k, n in METRICAS] + \
                [(k, n, lambda s, k=k: s["counts"][k]) for k, n in CONTAGENS] + [("ita", "ITA°", lambda s: s["ita"])]
        for k, nome, f in itens:
            a = [f(p[0]) for p in pares]; b = [f(p[1]) for p in pares]
            ic = icc(np.c_[a, b]); ba = bland_altman(a, b)
            linhas.append({"medida": nome, "n": len(a), **(ic or {}), **ba})
            if ic:
                R.append(f"| {nome} | {len(a)} | {ic['icc21']:.2f} {ic_txt(ic)} | {classifica_icc(ic['icc21'])} | {ic['icc31']:.2f} | "
                         f"{ba['vies']:.1f} | {ba['loa_inf']:.1f} a {ba['loa_sup']:.1f} | {ba['sem']:.1f} | {ba['mdc95']:.1f} |")
            else:
                R.append(f"| {nome} | {len(a)} | sem variação entre participantes | – | – | {ba['vies']:.1f} | – | – | – |")
            graf_ba(a, b, nome, os.path.join(args.saida, f"bland_altman_{k}.png"))
        R += ["", "ICC classificado por Koo & Li (2016). MDC95 = 1,96 × DP das diferenças: a menor mudança entre duas sessões que excede o erro de medida com 95% de confiança.", ""]
        grava_csv(os.path.join(args.saida, "repetibilidade.csv"), linhas)
        # por zona
        zl = []
        for k, nome in METRICAS:
            for z in range(1, 16):
                a, b = [], []
                for p in pares:
                    za = {q["i"]: q for q in p[0]["zones"]}.get(z); zb = {q["i"]: q for q in p[1]["zones"]}.get(z)
                    if za and zb:
                        a.append(za[k]); b.append(zb[k])
                if len(a) >= 3:
                    ic = icc(np.c_[a, b]); ba = bland_altman(a, b)
                    zl.append({"metrica": nome, "zona": z, "n": len(a), "icc21": ic["icc21"] if ic else "", "mdc95": ba["mdc95"]})
        grava_csv(os.path.join(args.saida, "repetibilidade_zonas.csv"), zl)
    else:
        R += ["São necessários ao menos 3 pares; o recomendado no protocolo é 30.", ""]

    # 2. concordância
    marc = [s for s in S if s.get("anotacoes")]
    R += ["## 2. Concordância com avaliadores", "", f"Sessões com marcação: {len(marc)}.", ""]
    avs = sorted({a for s in marc for a in s["anotacoes"]})
    comparacoes = [("App", av) for av in avs] + [(a, b) for i, a in enumerate(avs) for b in avs[i + 1:]]
    conc = []
    for fa, fb in comparacoes:
        ses = [s for s in marc if fb in s["anotacoes"] and (fa == "App" and s.get("lesoes") is not None or fa in s["anotacoes"])]
        if not ses:
            continue
        R += [f"### {fa} × {fb} ({len(ses)} sessões)", "", "| Tipo | n " + fa + " | n " + fb + " | Em comum | Sensibilidade* | Precisão* | F1 | ICC(2,1) das contagens |", "|---|---|---|---|---|---|---|---|"]
        for t_av, t_app in TIPOS:
            tp = na = nb = 0; ca, cb = [], []
            for s in ses:
                A = lesoes_app(s, t_app) if fa == "App" else lesoes_av(s, fa, t_av)
                B = lesoes_av(s, fb, t_av)
                tp += pareia(B, A, 2 * s["pxmm"]); na += len(A); nb += len(B); ca.append(len(A)); cb.append(len(B))
            ic = icc(np.c_[ca, cb]) if len(ses) >= 3 else None
            sens = tp / nb if nb else float("nan"); prec = tp / na if na else float("nan"); f1 = 2 * tp / (na + nb) if na + nb else float("nan")
            conc.append({"comparacao": f"{fa} x {fb}", "tipo": t_av, "n_a": na, "n_b": nb, "em_comum": tp, "sensibilidade": sens, "precisao": prec, "f1": f1, "icc_contagens": ic["icc21"] if ic else ""})
            R.append(f"| {t_av} | {na} | {nb} | {tp} | {pct(sens)} | {pct(prec)} | {pct(f1)} | {ic['icc21']:.2f} |" if ic else
                     f"| {t_av} | {na} | {nb} | {tp} | {pct(sens)} | {pct(prec)} | {pct(f1)} | – |")
        # Hayashi
        ga, gb = [], []
        for s in ses:
            def grau(fonte):
                if fonte == "App":
                    return s["hayG"], s["deteccao"] == "ai"
                h = [0, 0]
                for l in s["anotacoes"][fonte]["lesoes"]:
                    if l["tipo"] == "acne":
                        h[hemiface(s, l["x"], l["y"])] += 1
                return max(hayashi(h[0], False), hayashi(h[1], False)), False
            ga.append(grau(fa)[0]); gb.append(grau(fb)[0])
        kw = kappa_quadratico(ga, gb) if len(ses) >= 3 else float("nan")
        # rugas
        fs = []
        for s in ses:
            if not s["anotacoes"][fb].get("rugas"):
                continue  # avaliador não traçou rugas nesta sessão
            W, H, tol = s["W"], s["H"], s["pxmm"]
            mb = mascara_tracos(W, H, s["anotacoes"][fb].get("rugas", []), max(2, .5 * s["pxmm"]))
            if fa == "App":
                if not s.get("wrMask"):
                    continue
                ma = mascara_png(s["wrMask"], W, H)
            else:
                ma = mascara_tracos(W, H, s["anotacoes"][fa].get("rugas", []), max(2, .5 * s["pxmm"]))
            v = f1_linhas(mb, ma, tol)
            if v is not None:
                fs.append(v)
        R += ["", f"Grau de Hayashi: kappa ponderado quadrático = {kw:.2f}" if not math.isnan(kw) else "Grau de Hayashi: kappa requer ao menos 3 sessões.",
              f"Rugas: F1 médio com tolerância de 1 mm = {np.mean(fs):.0%} ({len(fs)} sessões)" if fs else "Rugas: sem traços para comparar.",
              "", f"*Sensibilidade e precisão tomam {fb} como referência.", ""]
    grava_csv(os.path.join(args.saida, "concordancia.csv"), conc)
    R += ["## Referências", "", "- McGraw KO, Wong SP. Forming inferences about some intraclass correlation coefficients. Psychol Methods. 1996;1(1):30–46.",
          "- Koo TK, Li MY. A guideline of selecting and reporting intraclass correlation coefficients for reliability research. J Chiropr Med. 2016;15(2):155–63.",
          "- Bland JM, Altman DG. Statistical methods for assessing agreement between two methods of clinical measurement. Lancet. 1986;1(8476):307–10.",
          "- Cohen J. Weighted kappa. Psychol Bull. 1968;70(4):213–20."]
    open(os.path.join(args.saida, "relatorio_validacao.md"), "w", encoding="utf-8").write("\n".join(R) + "\n")
    print("\n".join(R))
    print(f"\nArquivos gravados em {args.saida}/")


def ic_txt(ic):
    return "[IC não estimável]" if math.isnan(ic["lo"]) else f"[{ic['lo']:.2f}; {ic['hi']:.2f}]"


def pct(v):
    return "–" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.0%}"


def grava_csv(caminho, linhas):
    if not linhas:
        return
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list({k: 1 for l in linhas for k in l}))
        w.writeheader(); w.writerows(linhas)


def graf_ba(a, b, nome, caminho):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    a, b = np.asarray(a, float), np.asarray(b, float)
    m, d = (a + b) / 2, b - a
    ba = bland_altman(a, b)
    fig, ax = plt.subplots(figsize=(6, 4), dpi=120)
    ax.scatter(m, d, s=18, color="#0d6e74")
    for y, ls in [(ba["vies"], "-"), (ba["loa_inf"], "--"), (ba["loa_sup"], "--")]:
        ax.axhline(y, color="#555", ls=ls, lw=1)
    ax.set_title(f"Bland-Altman — {nome}")
    ax.set_xlabel("Média das duas sessões"); ax.set_ylabel("Reteste − teste")
    fig.tight_layout(); fig.savefig(caminho); plt.close(fig)


if __name__ == "__main__":
    main()
