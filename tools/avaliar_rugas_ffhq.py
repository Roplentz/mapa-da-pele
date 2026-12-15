"""Confere o modelo de rugas do modo IA contra os rótulos manuais do FFHQ-Wrinkle.

Reproduz em Python o preparo do app (v0.7.0): recorte do rosto pela pele do SegFormer com 7% de margem,
600 px de largura, Shades-of-Gray (p=6), normalização ImageNet, limiar 0,65. Mede Dice e F1 com
tolerância de 3 px em imagens de 1024 px.

Uso:
  python tools/avaliar_rugas_ffhq.py --fotos PASTA_FFHQ_1024 --rotulos PASTA_manual_wrinkle_masks \
      --seg modelos/segformer_b0_q8.onnx --rugas modelos/wrinkle_seg_q8.onnx

Rótulos: github.com/labhai/ffhq-wrinkle-dataset (CC BY-NC-SA 4.0). Fotos: FFHQ (NVlabs), mesma numeração.
Atenção: o Skinlens dividiu treino e teste de forma própria; parte da lista de teste oficial pode ter
entrado no treino do modelo, o que deixa o resultado otimista.
"""
import argparse
import glob
import os

import numpy as np
import onnxruntime as ort
from PIL import Image
from scipy.ndimage import binary_dilation

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def norm(a):
    return ((a.astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)[None]


def shades_of_gray(a, p=6):
    f = a.astype(np.float32) + 1
    il = np.power(np.mean(np.power(f, p), axis=(0, 1)), 1 / p)
    return np.clip(f * (il.mean() / il) - 1, 0, 255).astype(np.uint8)


def run_pad32(sess, arr):
    h, w = arr.shape[:2]
    H, W = (h + 31) // 32 * 32, (w + 31) // 32 * 32
    x = np.pad(norm(arr)[0].transpose(1, 2, 0), ((0, H - h), (0, W - w), (0, 0)), mode="reflect")
    return sess.run(None, {"image": np.ascontiguousarray(x.transpose(2, 0, 1)[None])})[0][0, 0, :h, :w]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fotos", required=True)
    ap.add_argument("--rotulos", required=True)
    ap.add_argument("--seg", required=True)
    ap.add_argument("--rugas", required=True)
    ap.add_argument("--limiar", type=float, default=0.65)
    a = ap.parse_args()
    so = ort.SessionOptions()
    so.intra_op_num_threads = 2
    seg = ort.InferenceSession(a.seg, so)
    wr = ort.InferenceSession(a.rugas, so)
    tot = np.zeros(5)
    k = np.ones((7, 7), bool)
    fotos = sorted(glob.glob(os.path.join(a.fotos, "*.png")))
    n = 0
    for f in fotos:
        nome = os.path.basename(f)
        rot = os.path.join(a.rotulos, nome)
        if not os.path.exists(rot):
            continue
        img = Image.open(f).convert("RGB")
        arr = np.array(img)
        S = img.size[0]
        lg = seg.run(None, {"input": norm(np.array(img.resize((512, 512), Image.BILINEAR)))})[0][0]
        c = lg.argmax(0)
        ys, xs = np.nonzero((c == 1) | (c == 10))
        s = S / 512
        x0, x1, y0, y1 = xs.min() * s, xs.max() * s, ys.min() * s, ys.max() * s
        m = 0.07 * (x1 - x0)
        X0, Y0 = int(max(0, x0 - m)), int(max(0, y0 - m))
        X1, Y1 = int(min(S, x1 + m)), int(min(S, y1 + m))
        crop = shades_of_gray(arr[Y0:Y1, X0:X1])
        cw, ch = X1 - X0, Y1 - Y0
        r = np.array(Image.fromarray(crop).resize((600, round(ch * 600 / cw)), Image.BILINEAR))
        p = 1 / (1 + np.exp(-run_pad32(wr, r)))
        P = np.zeros((S, S), np.float32)
        P[Y0:Y1, X0:X1] = np.array(Image.fromarray(p).resize((cw, ch), Image.BILINEAR))
        pr = P > a.limiar
        gt = np.array(Image.open(rot)) > 0
        tot += [(pr & gt).sum(), pr.sum(), gt.sum(),
                (pr & binary_dilation(gt, k)).sum(), (gt & binary_dilation(pr, k)).sum()]
        n += 1
    vp, npr, ngt, ptol, rtol = tot
    P_, R_ = ptol / max(npr, 1), rtol / max(ngt, 1)
    print(f"{n} fotos | Dice {2 * vp / (npr + ngt):.3f} | precisão {P_:.3f} | sensibilidade {R_:.3f} "
          f"(tolerância 3 px) | F1 {2 * P_ * R_ / max(P_ + R_, 1e-9):.3f}")


if __name__ == "__main__":
    main()
