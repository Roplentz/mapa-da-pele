#!/usr/bin/env python3
"""Mapa da Pele — avaliação por fototipo em bases públicas (PAD-UFES-20 e SCIN).

Mede, separadamente para cada fototipo de Fitzpatrick rotulado nas bases:
  1. o ITA° calculado como no app e a sugestão de fototipo pela foto (mesma conversão da anamnese);
  2. a concordância dessa sugestão com o fototipo das bases (kappa ponderado quadrático, acerto exato
     e com tolerância de uma classe, Spearman), com intervalo de confiança por bootstrap por paciente;
  3. um classificador simples recalibrado por validação cruzada (limiares entre as médias de ITA° por
     fototipo), como prévia do objetivo 5 do protocolo;
  4. a separação de melanina e hemoglobina (ICA de Tsumura et al., 1999, mesmo algoritmo do app):
     taxa de queda para os vetores de referência e índice de melanina por fototipo.

As fórmulas são as do app (app/index.html): sRGB → linear → XYZ (D65) → CIELAB; ITA° = atan((L* − 50)/b*)
com as medianas de L* e b* da pele; densidade óptica −ln(RGB linear + 1/255); FastICA (tanh) no plano
ortogonal a (1,1,1), aceitando a ICA só se ficar a menos de ~37° dos vetores de referência.

Diferença em relação ao app: as fotos das bases não são do rosto inteiro e não têm cartela. A pele é a
região fora do centro da imagem (onde fica a lesão no PAD-UFES-20) que passa num filtro largo de cor de
pele; a correção de cor é opcional (Shades-of-Gray p = 6, a reserva do app sem cartela).

Uso (linha de comando; no Colab use o caderno notebooks/01_avaliacao_fototipo.ipynb):
  python3 tools/avaliar_fototipo.py --pad /caminho/PAD-UFES-20 --scin /caminho/scin --saida resultados
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import math
import os
import re
import sys
from dataclasses import dataclass, asdict

import numpy as np

try:
    import pandas as pd
except ImportError:  # pragma: no cover
    sys.exit("Instale pandas: pip install pandas")
from PIL import Image

VERSAO = "1.0"
ROMANOS = ["I", "II", "III", "IV", "V", "VI"]
REF_MEL = np.array([-.77199, .15574, .61626])
REF_HB = np.array([.05264, .67932, -.73196])
LIMIARES_APP = [55, 41, 28, 19, 10]  # ITA° > 55 I; 41–55 II; 28–41 III; 19–28 IV; 10–19 V; ≤ 10 VI


# ----------------------------------------------------------------------------------------------
# Cor (mesmas fórmulas do app)
# ----------------------------------------------------------------------------------------------
def srgb_lin(u8: np.ndarray) -> np.ndarray:
    c = u8.astype(np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _flab(t):
    return np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)


def lin_lab(lin: np.ndarray):
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    x = (r * .4124 + g * .3576 + b * .1805) / .95047
    y = r * .2126 + g * .7152 + b * .0722
    z = (r * .0193 + g * .1192 + b * .9505) / 1.08883
    fx, fy, fz = _flab(x), _flab(y), _flab(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def luminancia(c):
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def shades_of_gray(lin: np.ndarray, p: int = 6) -> np.ndarray:
    """Reserva do app sem cartela: iluminante por Shades-of-Gray (p = 6), von Kries preservando a luminância."""
    s = np.power(np.power(lin.reshape(-1, 3)[::2] + 1e-4, p).mean(0), 1 / p)
    ill = s / luminancia(s)
    k = luminancia(ill) / ill
    return lin * k.astype(np.float32)


def ita_graus(L_med: float, b_med: float) -> float:
    return math.degrees(math.atan((L_med - 50) / max(b_med, .1)))


def fototipo_por_ita(ita: float, limiares=LIMIARES_APP) -> int:
    for k, t in enumerate(limiares):
        if ita > t:
            return k + 1
    return 6


# ----------------------------------------------------------------------------------------------
# Máscara de pele (fora da lesão central, filtro largo de cor de pele)
# ----------------------------------------------------------------------------------------------
def mascara_pele(u8: np.ndarray, excluir_centro: float = 0.0) -> np.ndarray:
    """Pixels de pele: crominância de pele (YCrCb, faixa larga para todos os tons), sem sombra nem estouro.
    excluir_centro: raio (fração do menor lado) do disco central excluído (a lesão, no PAD-UFES-20)."""
    f = u8.astype(np.float32)
    R, G, B = f[..., 0], f[..., 1], f[..., 2]
    Y = .299 * R + .587 * G + .114 * B
    Cr = (R - Y) * .713 + 128
    Cb = (B - Y) * .564 + 128
    m = (Cr >= 130) & (Cr <= 182) & (Cb >= 70) & (Cb <= 135) & (Y > 18) & (f.max(-1) < 250)
    if excluir_centro > 0:
        h, w = m.shape
        yy, xx = np.mgrid[0:h, 0:w]
        r = min(h, w) * excluir_centro
        m &= (yy - h / 2) ** 2 + (xx - w / 2) ** 2 > r * r
    return m


# ----------------------------------------------------------------------------------------------
# Cromóforos: FastICA no plano ortogonal a (1,1,1) — porte direto de chromoBasis() do app
# ----------------------------------------------------------------------------------------------
E1 = np.array([1 / math.sqrt(2), -1 / math.sqrt(2), 0])
E2 = np.array([1 / math.sqrt(6), 1 / math.sqrt(6), -2 / math.sqrt(6)])


def base_cromoforos(od: np.ndarray, rng=None):
    """od: (N,3) densidades ópticas da pele. Devolve dict com direções m, h, se caiu na referência e desvios."""
    def ref(motivo):
        return {"m": REF_MEL, "h": REF_HB, "fallback": True, "motivo": motivo, "desvio_m": None, "desvio_h": None}
    if len(od) < 500:
        return ref("poucos pixels")
    step = max(1, len(od) // 30000)
    od = od[::step]
    X, Yv = od @ E1, od @ E2
    N = len(X)
    mx, my = X.mean(), Yv.mean()
    a, b = X - mx, Yv - my
    cxx, cyy, cxy = (a * a).mean(), (b * b).mean(), (a * b).mean()
    tr, dt = cxx + cyy, cxx * cyy - cxy * cxy
    disc = math.sqrt(max(tr * tr / 4 - dt, 0))
    l1, l2 = tr / 2 + disc, tr / 2 - disc
    if l2 <= 1e-9:
        return ref("variação de cor insuficiente")
    v1 = np.array([l1 - cyy, cxy]) if abs(cxy) > 1e-12 else np.array([1.0, 0.0])
    E1p = v1 / np.linalg.norm(v1)
    E2p = np.array([-E1p[1], E1p[0]])
    Vw = np.stack([E1p / math.sqrt(l1), E2p / math.sqrt(l2)])
    Z = np.stack([a, b], 1) @ Vw.T  # (N,2)
    Wm = np.eye(2)
    for _ in range(200):
        U = Z @ Wm.T
        T = np.tanh(U)
        Wn = (T.T @ Z) / N - ((1 - T * T).mean(0))[:, None] * Wm
        A_ = Wn[0] @ Wn[0]; B_ = Wn[0] @ Wn[1]; C_ = Wn[1] @ Wn[1]
        s = math.sqrt(max(A_ * C_ - B_ * B_, 1e-30)); t = math.sqrt(A_ + C_ + 2 * s)
        Rm = np.array([[(C_ + s) / (s * t), -B_ / (s * t)], [-B_ / (s * t), (A_ + s) / (s * t)]])
        W2 = Rm @ Wn
        conv = max(abs(abs(W2[0] @ Wm[0]) - 1), abs(abs(W2[1] @ Wm[1]) - 1))
        Wm = W2
        if conv < 1e-6:
            break
    Amix = np.linalg.inv(Wm @ Vw)
    dirs = []
    for k in range(2):
        v = Amix[0, k] * E1 + Amix[1, k] * E2
        dirs.append(v / np.linalg.norm(v))
    o1 = abs(dirs[0] @ REF_MEL) + abs(dirs[1] @ REF_HB)
    o2 = abs(dirs[1] @ REF_MEL) + abs(dirs[0] @ REF_HB)
    m, h = (dirs[0], dirs[1]) if o1 >= o2 else (dirs[1], dirs[0])
    if m @ REF_MEL < 0: m = -m
    if h @ REF_HB < 0: h = -h
    cm, ch = float(m @ REF_MEL), float(h @ REF_HB)
    dm, dh = math.degrees(math.acos(min(1, cm))), math.degrees(math.acos(min(1, ch)))
    if cm < .8 or ch < .8 or abs(m @ h) > .95:
        r = ref("ICA instável")
        r.update(desvio_m=dm, desvio_h=dh)
        return r
    return {"m": m, "h": h, "fallback": False, "motivo": "ICA", "desvio_m": dm, "desvio_h": dh}


def decompor(od: np.ndarray, m: np.ndarray, h: np.ndarray):
    M = np.stack([m, h, np.ones(3)], 1)
    coef = od @ np.linalg.inv(M).T
    return coef[:, 0], coef[:, 1]


# ----------------------------------------------------------------------------------------------
# Uma imagem
# ----------------------------------------------------------------------------------------------
@dataclass
class Medida:
    ok: bool
    motivo: str = ""
    pixels_pele: int = 0
    fracao_pele: float = 0.0
    L: float = float("nan")
    b: float = float("nan")
    ita: float = float("nan")
    ft_foto: int = 0
    ica_fallback: bool = True
    ica_motivo: str = ""
    ica_desvio_m: float = float("nan")
    ica_desvio_h: float = float("nan")
    melanina_ref: float = float("nan")
    hemoglobina_ref: float = float("nan")


def medir_imagem(caminho: str, excluir_centro: float, correcao: str = "nenhuma", lado_max: int = 512,
                 min_pixels: int = 1500) -> Medida:
    try:
        im = Image.open(caminho).convert("RGB")
    except Exception as e:  # imagem corrompida ou ausente
        return Medida(False, f"não abriu: {e.__class__.__name__}")
    s = lado_max / max(im.size)
    if s < 1:
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.BILINEAR)
    u8 = np.asarray(im)
    pele = mascara_pele(u8, excluir_centro)
    n = int(pele.sum())
    if n < min_pixels:
        return Medida(False, "pele insuficiente", n, n / pele.size)
    lin = srgb_lin(u8)
    if correcao == "sog":
        lin = shades_of_gray(lin)
    L, A, B = lin_lab(lin)
    Lm, bm = float(np.median(L[pele])), float(np.median(B[pele]))
    ita = ita_graus(Lm, bm)
    od = -np.log(np.clip(lin[pele], 0, None) + 1 / 255)
    base = base_cromoforos(od)
    mel, hb = decompor(od, REF_MEL, REF_HB)  # sempre na base de referência, para comparar entre fotos
    return Medida(True, "", n, n / pele.size, Lm, bm, ita, fototipo_por_ita(ita), bool(base["fallback"]), base["motivo"],
                  base["desvio_m"] if base["desvio_m"] is not None else float("nan"),
                  base["desvio_h"] if base["desvio_h"] is not None else float("nan"),
                  float(np.median(mel)), float(np.median(hb)))


# ----------------------------------------------------------------------------------------------
# Leitura das bases
# ----------------------------------------------------------------------------------------------
def _ft(v) -> float:
    """Converte rótulos de fototipo ('FST3', 'III', 3, 'V-VI'…) em 1–6; NaN se não houver."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return float("nan")
    s = str(v).strip().upper()
    m = re.search(r"([1-6])", s)
    if m:
        return float(m.group(1))
    m = re.fullmatch(r"(VI|V|IV|III|II|I)", s)
    if m:
        return float(ROMANOS.index(m.group(1)) + 1)
    return float("nan")


def _achar_arquivos(raiz: str):
    idx = {}
    for d, _, fs in os.walk(raiz):
        for f in fs:
            if f.lower().endswith((".png", ".jpg", ".jpeg")):
                idx.setdefault(f, os.path.join(d, f))
    return idx


def ler_pad(raiz: str) -> pd.DataFrame:
    """PAD-UFES-20 (Pacheco et al., 2020): metadata.csv + imagens (pastas imgs_part_*)."""
    csvs = [os.path.join(d, f) for d, _, fs in os.walk(raiz) for f in fs if f.lower() == "metadata.csv"]
    if not csvs:
        raise FileNotFoundError(f"metadata.csv não encontrado em {raiz}")
    md = pd.read_csv(csvs[0])
    col_ft = next((c for c in md.columns if re.search(r"fit[sz]?[pz]?atrick", c, re.I)), None)
    if col_ft is None:
        raise KeyError(f"coluna de fototipo não encontrada; colunas: {list(md.columns)}")
    arqs = _achar_arquivos(raiz)
    out = pd.DataFrame({
        "base": "PAD-UFES-20",
        "id_imagem": md["img_id"].astype(str),
        "paciente": md.get("patient_id", md["img_id"]).astype(str),
        "ft_rotulo": md[col_ft].map(_ft),
        "fonte_rotulo": "base (clínico)",
        "monk": np.nan,
        "regiao": md.get("region", pd.Series([None] * len(md))).astype(str),
    })
    out["caminho"] = out["id_imagem"].map(arqs.get)
    return out


def ler_scin(raiz: str, rotulo: str = "dermatologista") -> pd.DataFrame:
    """SCIN (Ward et al., 2024): scin_cases.csv + scin_labels.csv + imagens.
    rotulo: 'dermatologista' (mediana dos rótulos eFST) ou 'autorrelato' (sFST)."""
    def acha(nome):
        for d, _, fs in os.walk(raiz):
            for f in fs:
                if f.lower() == nome:
                    return os.path.join(d, f)
        return None
    pc, pl = acha("scin_cases.csv"), acha("scin_labels.csv")
    if not pc:
        raise FileNotFoundError(f"scin_cases.csv não encontrado em {raiz}")
    cases = pd.read_csv(pc)
    if pl:
        cases = cases.merge(pd.read_csv(pl), on="case_id", how="left", suffixes=("", "_lab"))
    cols_derm = [c for c in cases.columns if re.search(r"dermatologist.*fitzpatrick|fitzpatrick.*dermatologist", c, re.I)]
    col_self = next((c for c in cases.columns if re.search(r"fitzpatrick", c, re.I) and c not in cols_derm), None)
    cols_monk = [c for c in cases.columns if re.search(r"monk", c, re.I)]
    cols_img = [c for c in cases.columns if re.fullmatch(r"image_\d+_path", c)]
    if not cols_img:
        raise KeyError(f"colunas de imagem não encontradas; colunas: {list(cases.columns)}")
    if rotulo == "dermatologista":
        ft = cases[cols_derm].apply(lambda r: np.nanmedian([_ft(v) for v in r]) if any(not math.isnan(_ft(v)) for v in r) else np.nan, axis=1) if cols_derm else np.nan
        fonte = "dermatologista (eFST)"
    else:
        ft = cases[col_self].map(_ft) if col_self else np.nan
        fonte = "autorrelato (sFST)"
    monk = cases[cols_monk].apply(lambda r: np.nanmean([_num(v) for v in r]) if any(not math.isnan(_num(v)) for v in r) else np.nan, axis=1) if cols_monk else np.nan
    arqs = _achar_arquivos(raiz)
    linhas = []
    for i, r in cases.iterrows():
        for c in cols_img:
            p = r[c]
            if isinstance(p, str) and p:
                nome = os.path.basename(p)
                linhas.append({"base": "SCIN", "id_imagem": nome, "paciente": str(r["case_id"]),
                               "ft_rotulo": ft[i] if not np.isscalar(ft) else ft, "fonte_rotulo": fonte,
                               "monk": monk[i] if not np.isscalar(monk) else monk, "regiao": "",
                               "caminho": arqs.get(nome) or (os.path.join(raiz, p) if os.path.exists(os.path.join(raiz, p)) else None)})
    out = pd.DataFrame(linhas)
    out["ft_rotulo"] = out["ft_rotulo"].round()  # mediana de 2 rótulos pode dar x.5: arredonda
    return out


def _num(v):
    try:
        x = float(re.search(r"(\d+(\.\d+)?)", str(v)).group(1))
        return x
    except Exception:
        return float("nan")


# ----------------------------------------------------------------------------------------------
# Métricas
# ----------------------------------------------------------------------------------------------
def kappa_quadratico(a, b, k=6) -> float:
    a, b = np.asarray(a, int) - 1, np.asarray(b, int) - 1
    O = np.zeros((k, k))
    for i, j in zip(a, b):
        O[i, j] += 1
    n = O.sum()
    if n == 0:
        return float("nan")
    W = np.array([[(i - j) ** 2 for j in range(k)] for i in range(k)]) / (k - 1) ** 2
    E = np.outer(O.sum(1), O.sum(0)) / n
    den = (W * E).sum()
    return float(1 - (W * O).sum() / den) if den > 0 else float("nan")


def spearman(a, b) -> float:
    a, b = pd.Series(a).rank(), pd.Series(b).rank()
    if a.std() == 0 or b.std() == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def concordancia(y, yhat):
    y, yhat = np.asarray(y, int), np.asarray(yhat, int)
    return {"n": int(len(y)), "kappa_ponderado": kappa_quadratico(y, yhat),
            "acerto_exato": float((y == yhat).mean()) if len(y) else float("nan"),
            "acerto_mais_menos_1": float((abs(y - yhat) <= 1).mean()) if len(y) else float("nan"),
            "spearman": spearman(y, yhat)}


def bootstrap_por_paciente(df, fn, n=1000, seed=7):
    """IC95% por bootstrap reamostrando pacientes (várias fotos do mesmo paciente não são independentes)."""
    rng = np.random.default_rng(seed)
    grupos = {p: g.index.values for p, g in df.groupby("paciente")}
    chaves = list(grupos)
    vals = []
    for _ in range(n):
        idx = np.concatenate([grupos[c] for c in rng.choice(chaves, len(chaves))])
        v = fn(df.loc[idx])
        if not math.isnan(v):
            vals.append(v)
    if len(vals) < 20:
        return (float("nan"), float("nan"))
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))


def limiares_por_medias(ita, ft):
    """Classificador simples recalibrado: limiares no ponto médio entre as médias de ITA° de fototipos vizinhos."""
    med = {k: np.mean(ita[ft == k]) for k in range(1, 7) if (ft == k).sum() >= 3}
    ks = sorted(med)
    if len(ks) < 2:
        return None
    lim = []
    for k in range(1, 6):
        a = med.get(k, None); b = med.get(k + 1, None)
        if a is None or b is None:
            # interpola entre as classes conhecidas mais próximas
            esq = [x for x in ks if x <= k]; dir_ = [x for x in ks if x >= k + 1]
            if not esq or not dir_:
                lim.append(LIMIARES_APP[k - 1]); continue
            a, b = med[esq[-1]], med[dir_[0]]
        lim.append((a + b) / 2)
    lim = list(np.maximum.accumulate(np.array(lim)[::-1])[::-1])  # decrescente
    return lim


def validacao_cruzada(df, k=5, seed=7):
    """Recalibração dos limiares por validação cruzada agrupada por paciente."""
    rng = np.random.default_rng(seed)
    pac = rng.permutation(np.array(df["paciente"].unique(), dtype=object))
    dobra = {p: i % k for i, p in enumerate(pac)}
    pred = pd.Series(index=df.index, dtype=float)
    for f in range(k):
        te = df["paciente"].map(dobra) == f
        lim = limiares_por_medias(df.loc[~te, "ita"].values, df.loc[~te, "ft_rotulo"].values)
        if lim is None:
            continue
        pred[te] = [fototipo_por_ita(v, lim) for v in df.loc[te, "ita"]]
    ok = pred.notna()
    return concordancia(df.loc[ok, "ft_rotulo"], pred[ok]), limiares_por_medias(df["ita"].values, df["ft_rotulo"].values)


def resumir(df: pd.DataFrame, nome: str, boot: int = 1000) -> dict:
    d = df[df["ok"] & df["ft_rotulo"].between(1, 6)].copy()
    d["ft_rotulo"] = d["ft_rotulo"].astype(int)
    d = d.reset_index(drop=True)
    r = {"base": nome, "imagens_lidas": int(len(df)), "imagens_validas": int(len(d)),
         "sem_pele_suficiente": int((~df["ok"]).sum()),
         "fonte_rotulo": df["fonte_rotulo"].iloc[0] if len(df) else ""}
    if len(d) < 10:
        r["aviso"] = "menos de 10 imagens válidas com fototipo rotulado"
        return r
    r["app"] = concordancia(d["ft_rotulo"], d["ft_foto"])
    r["app"]["ic95_kappa"] = bootstrap_por_paciente(d, lambda x: kappa_quadratico(x["ft_rotulo"], x["ft_foto"]), boot)
    r["recalibrado"], lim = validacao_cruzada(d)
    r["limiares_recalibrados"] = [round(x, 1) for x in lim] if lim else None
    r["spearman_ita_fototipo"] = spearman(d["ita"], d["ft_rotulo"])
    if d["monk"].notna().sum() >= 10:
        dm = d[d["monk"].notna()]
        r["spearman_ita_monk"] = spearman(dm["ita"], dm["monk"])
    por = []
    for k in range(1, 7):
        g = d[d["ft_rotulo"] == k]
        if len(g) == 0:
            continue
        por.append({"fototipo": ROMANOS[k - 1], "n": int(len(g)),
                    "ita_mediana": float(g["ita"].median()), "ita_p25": float(g["ita"].quantile(.25)), "ita_p75": float(g["ita"].quantile(.75)),
                    "acerto_exato": float((g["ft_foto"] == k).mean()), "acerto_mais_menos_1": float((abs(g["ft_foto"] - k) <= 1).mean()),
                    "erro_medio_classes": float((g["ft_foto"] - k).mean()),
                    "ica_queda_referencia": float(g["ica_fallback"].mean()),
                    "melanina_mediana": float(g["melanina_ref"].median()),
                    "hemoglobina_mediana": float(g["hemoglobina_ref"].median()),
                    "fracao_pele_mediana": float(g["fracao_pele"].median())})
    r["por_fototipo"] = por
    r["spearman_melanina_fototipo"] = spearman(d["melanina_ref"], d["ft_rotulo"])
    cm = pd.crosstab(pd.Categorical(d["ft_rotulo"].map(lambda k: ROMANOS[k - 1]), ROMANOS),
                     pd.Categorical(d["ft_foto"].map(lambda k: ROMANOS[k - 1]), ROMANOS), dropna=False)
    r["matriz_confusao"] = {"linhas_rotulo": ROMANOS, "colunas_foto": ROMANOS, "valores": cm.values.tolist()}
    return r


# ----------------------------------------------------------------------------------------------
# Relatório
# ----------------------------------------------------------------------------------------------
def _fig_png(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode()


def graficos(df: pd.DataFrame, nome: str) -> list[tuple[str, str]]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = df[df["ok"] & df["ft_rotulo"].between(1, 6)]
    out = []
    if len(d) < 10:
        return out
    grupos = [d.loc[d["ft_rotulo"] == k, "ita"].values for k in range(1, 7)]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.boxplot([g if len(g) else [np.nan] for g in grupos], showfliers=False)
    ax.set_xticks(range(1, 7), ROMANOS)  # compatível com matplotlib antigo e novo
    for t in LIMIARES_APP:
        ax.axhline(t, color="#0E5A64", lw=.8, ls="--", alpha=.6)
    ax.set_xlabel(f"Fototipo rotulado: {d['fonte_rotulo'].iloc[0]}"); ax.set_ylabel("ITA° da foto")
    ax.set_title(f"{nome}: ITA° por fototipo (linhas = limiares do app)")
    out.append(("ITA° por fototipo", _fig_png(fig))); plt.close(fig)

    cm = np.zeros((6, 6))
    for a, b in zip(d["ft_rotulo"].astype(int), d["ft_foto"].astype(int)):
        cm[a - 1, b - 1] += 1
    fig, ax = plt.subplots(figsize=(4.6, 4))
    ax.imshow(cm, cmap="BuGn")
    for i in range(6):
        for j in range(6):
            if cm[i, j]:
                ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=9)
    ax.set_xticks(range(6), ROMANOS); ax.set_yticks(range(6), ROMANOS)
    ax.set_xlabel("Sugestão pela foto"); ax.set_ylabel("Rótulo da base"); ax.set_title(f"{nome}: matriz de confusão")
    out.append(("Matriz de confusão", _fig_png(fig))); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    taxa = [d.loc[d["ft_rotulo"] == k, "ica_fallback"].mean() if (d["ft_rotulo"] == k).any() else np.nan for k in range(1, 7)]
    ax.bar(ROMANOS, np.array(taxa) * 100, color="#0E5A64")
    ax.set_ylabel("% das fotos"); ax.set_ylim(0, 100)
    ax.set_title(f"{nome}: ICA caiu nos vetores de referência")
    out.append(("Queda da ICA por fototipo", _fig_png(fig))); plt.close(fig)
    return out


def _fmt(x, p=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if isinstance(x, float):
        return f"{x:.{p}f}".replace(".", ",")
    return str(x)


def relatorio_html(resumos: list[dict], figs: dict, correcao: str) -> str:
    css = ("body{font:15px/1.5 Inter,system-ui,sans-serif;color:#15282C;max-width:980px;margin:24px auto;padding:0 16px}"
           "h1{font-size:24px}h2{font-size:19px;margin-top:28px}table{border-collapse:collapse;margin:8px 0 16px;font-size:14px}"
           "td,th{border-bottom:1px solid #DCE4E6;padding:6px 10px;text-align:right}th{color:#5B6F74;font-weight:500}"
           "td:first-child,th:first-child{text-align:left}.nota{color:#5B6F74;font-size:13px}img{max-width:100%}")
    h = [f"<!doctype html><meta charset=utf-8><title>Mapa da Pele — avaliação por fototipo</title><style>{css}</style>",
         "<h1>Mapa da Pele — avaliação por fototipo em bases públicas</h1>",
         f"<p class=nota>Script versão {VERSAO}. Correção de cor: {'Shades-of-Gray (p = 6)' if correcao == 'sog' else 'nenhuma'}. "
         "Sugestão de fototipo pela foto com a mesma conversão do app (ITA° &gt; 55 I; 41–55 II; 28–41 III; 19–28 IV; 10–19 V; ≤ 10 VI). "
         "Uso acadêmico; bases de terceiros, ver licenças.</p>"]
    for r in resumos:
        h.append(f"<h2>{r['base']} — rótulo: {r.get('fonte_rotulo', '')}</h2>")
        h.append(f"<p>Imagens lidas: {r['imagens_lidas']} · válidas com fototipo: {r['imagens_validas']} · sem pele suficiente: {r['sem_pele_suficiente']}</p>")
        if "app" not in r:
            h.append(f"<p class=nota>{r.get('aviso', '')}</p>"); continue
        a, c = r["app"], r["recalibrado"]
        ic = r["app"]["ic95_kappa"]
        h.append("<table><tr><th>Método</th><th>n</th><th>Kappa ponderado</th><th>Acerto exato</th><th>Acerto ±1 classe</th><th>Spearman</th></tr>"
                 f"<tr><td>Conversão do app</td><td>{a['n']}</td><td>{_fmt(a['kappa_ponderado'])} [{_fmt(ic[0])}; {_fmt(ic[1])}]</td>"
                 f"<td>{_fmt(a['acerto_exato']*100,0)}%</td><td>{_fmt(a['acerto_mais_menos_1']*100,0)}%</td><td>{_fmt(a['spearman'])}</td></tr>"
                 f"<tr><td>Limiares recalibrados (validação cruzada 5×, por paciente)</td><td>{c['n']}</td><td>{_fmt(c['kappa_ponderado'])}</td>"
                 f"<td>{_fmt(c['acerto_exato']*100,0)}%</td><td>{_fmt(c['acerto_mais_menos_1']*100,0)}%</td><td>{_fmt(c['spearman'])}</td></tr></table>")
        if r.get("limiares_recalibrados"):
            h.append(f"<p class=nota>Limiares recalibrados com todas as imagens: {', '.join(_fmt(x,1) for x in r['limiares_recalibrados'])} (app: 55, 41, 28, 19, 10).</p>")
        h.append(f"<p>Spearman ITA° × fototipo: {_fmt(r['spearman_ita_fototipo'])} · melanina × fototipo: {_fmt(r['spearman_melanina_fototipo'])}"
                 + (f" · ITA° × Monk: {_fmt(r['spearman_ita_monk'])}" if 'spearman_ita_monk' in r else "") + "</p>")
        h.append("<table><tr><th>Fototipo</th><th>n</th><th>ITA° mediano [P25; P75]</th><th>Acerto exato</th><th>Acerto ±1</th>"
                 "<th>Erro médio (classes)</th><th>ICA na referência</th><th>Melanina (mediana)</th><th>Pele na foto</th></tr>")
        for p in r["por_fototipo"]:
            h.append(f"<tr><td>{p['fototipo']}</td><td>{p['n']}</td><td>{_fmt(p['ita_mediana'],1)} [{_fmt(p['ita_p25'],1)}; {_fmt(p['ita_p75'],1)}]</td>"
                     f"<td>{_fmt(p['acerto_exato']*100,0)}%</td><td>{_fmt(p['acerto_mais_menos_1']*100,0)}%</td><td>{_fmt(p['erro_medio_classes'])}</td>"
                     f"<td>{_fmt(p['ica_queda_referencia']*100,0)}%</td><td>{_fmt(p['melanina_mediana'],3)}</td><td>{_fmt(p['fracao_pele_mediana']*100,0)}%</td></tr>")
        h.append("</table><p class=nota>Erro médio positivo: a foto sugere fototipo mais alto (pele mais escura) que o rótulo.</p>")
        for titulo, png in figs.get(r["base"] + r.get("fonte_rotulo", ""), []):
            h.append(f"<p><b>{titulo}</b><br><img src='data:image/png;base64,{png}'></p>")
    h.append("<h2>Como ler</h2><ul class=nota><li>Kappa ponderado: 0,41–0,60 moderado; 0,61–0,80 bom; acima de 0,80 muito bom.</li>"
             "<li>Critério do protocolo para a foto deixar de ser só apoio: kappa ≥ 0,60 e acerto ±1 ≥ 90% em todos os fototipos.</li>"
             "<li>As fotos dessas bases não têm cartela nem rosto inteiro: o resultado é um piso para o app com captura padronizada.</li>"
             "<li>Referências: Pacheco et al., Data in Brief 2020 (PAD-UFES-20, CC BY 4.0); Ward et al., JAMA Netw Open 2024 (SCIN); "
             "Tsumura et al., JOSA A 1999; Chardon et al., 1991; Osto et al., 2022.</li></ul>")
    return "\n".join(h)


# ----------------------------------------------------------------------------------------------
# Execução
# ----------------------------------------------------------------------------------------------
def avaliar(tab: pd.DataFrame, excluir_centro: float, correcao: str, limite: int | None = None, progresso=True) -> pd.DataFrame:
    tab = tab[tab["caminho"].notna()].copy()
    if limite:
        tab = tab.sample(min(limite, len(tab)), random_state=7)
    res = []
    for i, (_, r) in enumerate(tab.iterrows()):
        m = medir_imagem(r["caminho"], excluir_centro, correcao)
        res.append(asdict(m))
        if progresso and (i + 1) % 200 == 0:
            print(f"  {i + 1}/{len(tab)} imagens")
    return pd.concat([tab.reset_index(drop=True), pd.DataFrame(res)], axis=1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pad", help="pasta do PAD-UFES-20 (com metadata.csv e imagens)")
    ap.add_argument("--scin", help="pasta do SCIN (com scin_cases.csv, scin_labels.csv e imagens)")
    ap.add_argument("--scin-rotulo", choices=["dermatologista", "autorrelato", "ambos"], default="ambos")
    ap.add_argument("--correcao", choices=["nenhuma", "sog"], default="nenhuma",
                    help="sog = Shades-of-Gray p=6 (reserva do app sem cartela); em fotos quase só de pele ela apaga a cor")
    ap.add_argument("--limite", type=int, default=None, help="máximo de imagens por base (amostra aleatória)")
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--saida", default="resultados_fototipo")
    a = ap.parse_args(argv)
    os.makedirs(a.saida, exist_ok=True)
    resumos, figs, tabelas = [], {}, []
    alvos = []
    if a.pad:
        alvos.append(("PAD-UFES-20", ler_pad(a.pad), 0.30))  # lesão centralizada: exclui o disco central
    if a.scin:
        for rot in (["dermatologista", "autorrelato"] if a.scin_rotulo == "ambos" else [a.scin_rotulo]):
            alvos.append(("SCIN", ler_scin(a.scin, rot), 0.0))
    if not alvos:
        ap.error("informe --pad e/ou --scin")
    cache = {}
    for nome, tab, exc in alvos:
        print(f"{nome} ({tab['fonte_rotulo'].iloc[0] if len(tab) else ''}): {tab['caminho'].notna().sum()} imagens encontradas")
        chave = (nome, a.correcao)
        if chave in cache:  # o SCIN com o outro rótulo reaproveita as medidas das mesmas imagens
            df = tab.drop(columns=["caminho"]).merge(cache[chave], on="id_imagem", how="inner")
        else:
            df = avaliar(tab, exc, a.correcao, a.limite)
            cache[chave] = df[["id_imagem", "caminho"] + list(Medida.__dataclass_fields__)].drop_duplicates("id_imagem")
        r = resumir(df, nome, a.boot)
        resumos.append(r)
        figs[nome + r.get("fonte_rotulo", "")] = graficos(df, nome)
        df.to_csv(os.path.join(a.saida, f"medidas_{nome}_{r.get('fonte_rotulo', '').split(' ')[0]}.csv"), index=False)
        tabelas.append(df)
    with open(os.path.join(a.saida, "resumo.json"), "w", encoding="utf-8") as f:
        json.dump({"versao": VERSAO, "correcao": a.correcao, "resumos": resumos}, f, ensure_ascii=False, indent=2, default=float)
    with open(os.path.join(a.saida, "relatorio.html"), "w", encoding="utf-8") as f:
        f.write(relatorio_html(resumos, figs, a.correcao))
    for r in resumos:
        if "app" in r:
            print(f"{r['base']} [{r['fonte_rotulo']}] n={r['app']['n']} kappa={r['app']['kappa_ponderado']:.2f} "
                  f"±1={r['app']['acerto_mais_menos_1']:.0%} | recalibrado kappa={r['recalibrado']['kappa_ponderado']:.2f}")
    print(f"Relatório: {os.path.join(a.saida, 'relatorio.html')}")
    return resumos


if __name__ == "__main__":
    main()
