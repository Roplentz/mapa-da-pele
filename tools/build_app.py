#!/usr/bin/env python3
"""Monta a pasta app/ com tudo que a página precisa para rodar offline no navegador.

O que faz (cada etapa pula se o arquivo já existe):
  1. Baixa o MediaPipe Tasks Vision 0.10.14 (Apache-2.0) -> app/vision_bundle.js, app/wasm/
  2. Baixa o ONNX Runtime Web 1.22.0 (MIT) -> app/ort/
  3. Baixa o modelo Face Landmarker (Apache-2.0) e o embute em app/face_model.js
  4. Com --ai: baixa os modelos de pesquisa (uso NÃO comercial), comprime os pesos para int8
     (tools/quantize_weights.py) e embute em app/ai/*.js (arquivos .js porque o host de
     artifacts do Claude só serve extensões conhecidas)

Uso:  python3 tools/build_app.py [--ai]
Requisitos: Python 3.10+, curl, tar; com --ai também `pip install onnx onnxruntime`.
"""
import base64, io, os, subprocess, sys, tarfile, urllib.request, shutil, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP, CACHE = os.path.join(ROOT, "app"), os.path.join(ROOT, ".cache")
os.makedirs(CACHE, exist_ok=True)

def get(url, dest):
    if os.path.exists(dest):
        return dest
    print("baixando", url)
    urllib.request.urlretrieve(url, dest)
    return dest

def npm_file(pkg, ver, inner, dest):
    if os.path.exists(dest):
        return
    meta = json.load(urllib.request.urlopen(f"https://registry.npmjs.org/{pkg}/{ver}"))
    tgz = get(meta["dist"]["tarball"], os.path.join(CACHE, f"{pkg.replace('/', '_')}-{ver}.tgz"))
    with tarfile.open(tgz) as t:
        data = t.extractfile("package/" + inner).read()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, "wb").write(data)

def b64_module(src, dest_prefix):
    name = dest_prefix + ".js"
    open(name, "w").write('export default "' + base64.b64encode(open(src, "rb").read()).decode() + '";\n')
    print("gerado", os.path.relpath(name, ROOT))

def main():
    # 1. MediaPipe
    npm_file("@mediapipe/tasks-vision", "0.10.14", "vision_bundle.mjs", os.path.join(APP, "vision_bundle.js"))
    for f in ("vision_wasm_internal.js", "vision_wasm_internal.wasm"):
        npm_file("@mediapipe/tasks-vision", "0.10.14", "wasm/" + f, os.path.join(APP, "wasm", f))
    # 2. ONNX Runtime Web
    for f in ("ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"):
        npm_file("onnxruntime-web", "1.22.0", "dist/" + f, os.path.join(APP, "ort", f))
    # 2b. Cliente Supabase (cadastro, anamnese e sincronização; só funciona fora do visualizador de artifacts)
    npm_file("@supabase/supabase-js", "2.120.1", "dist/umd/supabase.js", os.path.join(APP, "supabase.js"))
    # 2c. Fontes da interface (Inter e IBM Plex Mono, OFL), servidas pelo próprio app
    for w in (400, 500, 600, 700):
        npm_file("@fontsource/inter", "5.3.2", f"files/inter-latin-{w}-normal.woff2", os.path.join(APP, "fonts", f"inter-{w}.woff2"))
    for w in (500, 600):
        npm_file("@fontsource/ibm-plex-mono", "5.3.2", f"files/ibm-plex-mono-latin-{w}-normal.woff2", os.path.join(APP, "fonts", f"plex-mono-{w}.woff2"))
    # 3. Face Landmarker
    fl = get("https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
             os.path.join(CACHE, "face_landmarker.task"))
    if not os.path.exists(os.path.join(APP, "face_model.js")):
        b64_module(fl, os.path.join(APP, "face_model"))
    # 4. Modelos de pesquisa
    if "--ai" in sys.argv:
        q = os.path.join(ROOT, "tools", "quantize_weights.py")
        models = [
            ("https://github.com/yakhyo/face-parsing/releases/download/weights/segformer_b0.onnx", "seg", 1024, 1),
            ("https://github.com/SyueFa/Skinlens/releases/download/models-v1/wrinkle_seg.onnx", "wr", 150000, 2),
            ("https://github.com/SyueFa/Skinlens/releases/download/models-v1/acne_seg.onnx", "ac", 1024, 2),
        ]
        for url, key, min_size, parts in models:
            raw = get(url, os.path.join(CACHE, os.path.basename(url)))
            q8 = os.path.join(CACHE, key + "_q8.onnx")
            if not os.path.exists(q8):
                subprocess.check_call([sys.executable, q, raw, q8, str(min_size)])
            b = open(q8, "rb").read(); size = -(-len(b) // parts)
            os.makedirs(os.path.join(APP, "ai"), exist_ok=True)
            for i in range(parts):
                name = os.path.join(APP, "ai", f"{key}_{i}.js")
                open(name, "w").write('export default "' + base64.b64encode(b[i*size:(i+1)*size]).decode() + '";\n')
                print("gerado", os.path.relpath(name, ROOT))
    print("\nPronto. Sirva a pasta app/ por HTTP, por exemplo:  python3 -m http.server -d app 8000")

if __name__ == "__main__":
    main()
