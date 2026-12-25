# Licenças

| Componente | Licença | Uso comercial | Distribuição |
|---|---|---|---|
| Código deste repositório | a definir pelo autor | — | — |
| MediaPipe Tasks Vision e Face Landmarker | Apache-2.0 | sim | sempre embutido (`tools/build_app.py`) |
| ONNX Runtime Web | MIT | sim | sempre embutido, só executa se o modo pesquisa rodar IA |
| Cliente Supabase JS, fontes Inter/IBM Plex Mono | MIT / OFL | sim | sempre embutido |
| Métodos adaptados do Skinlens (cor, reflexo, decomposição por ICA) | MIT | sim | código deste repositório |
| Vetores de referência de melanina/hemoglobina (Skinlens, FFHQ) | CC BY-NC-SA 4.0 | **não** | **literal no código-fonte** (`app/index.html`, constante `REF`), não é um modelo baixado — está no repositório e em todo build, comercial incluído |
| U-Net de rugas (Skinlens, FFHQ-Wrinkle) | CC BY-NC-SA 4.0 | **não** | só com `tools/build_app.py --ai`; ausente do build sem essa flag |
| U-Net de acne (Skinlens, ACNE04 + Acne04-v2) | uso acadêmico | **não** | só com `--ai`; ausente do build sem essa flag |
| SegFormer-B0 face parsing (yakhyo, código MIT; pesos CelebAMask-HQ) | pesos: não comercial | **não** | só com `--ai`; ausente do build sem essa flag |

Os três modelos ONNX (U-Net de rugas, U-Net de acne, SegFormer) não ficam no repositório: `tools/build_app.py --ai` baixa das fontes originais e comprime localmente, e só entram no bundle quando essa flag é usada. Um build comercial que não rode `--ai` já os exclui.

**`REF` é diferente: não depende do build.** É uma constante com os dois vetores (melanina e hemoglobina) publicados pelo Skinlens (FFHQ, CC BY-NC-SA), escrita diretamente em `app/index.html` (`chromoBasis`, função que roda em todo modo, comercial incluído — ver `docs/COMERCIAL-DOCUMENTAL.md` para a cadeia completa de índices que dependem dela). Ocultar os três modelos ONNX no modo comercial não resolve essa dependência, porque `REF` nunca é removida do bundle e é usada mesmo quando a IA está desligada.

Para uso comercial sem essa dependência: (a) estimar vetores de melanina/hemoglobina em base própria (fotos com consentimento, câmera e luz controladas) e substituir `REF`, ou (b) não calcular os índices que dependem de `REF` no modo comercial até isso acontecer — ver a proposta em `docs/COMERCIAL-DOCUMENTAL.md`. O mesmo vale para os três modelos ONNX, quando liberados para pesquisa: versões próprias treinadas e validadas antes de qualquer uso comercial.
