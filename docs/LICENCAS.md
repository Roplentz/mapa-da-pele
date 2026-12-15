# Licenças

| Componente | Licença | Uso comercial |
|---|---|---|
| Código deste repositório | a definir pelo autor | — |
| MediaPipe Tasks Vision e Face Landmarker | Apache-2.0 | sim |
| ONNX Runtime Web | MIT | sim |
| Métodos adaptados do Skinlens (cor, reflexo, cromóforos) | MIT | sim |
| Vetores de referência de melanina/hemoglobina (Skinlens, FFHQ) | CC BY-NC-SA 4.0 | **não** |
| U-Net de rugas (Skinlens, FFHQ-Wrinkle) | CC BY-NC-SA 4.0 | **não** |
| U-Net de acne (Skinlens, ACNE04 + Acne04-v2) | uso acadêmico | **não** |
| SegFormer-B0 face parsing (yakhyo, código MIT; pesos CelebAMask-HQ) | pesos: não comercial | **não** |

Os modelos não ficam no repositório: `tools/build_app.py --ai` baixa das fontes originais e comprime localmente.

Para uso comercial: substituir os modelos por versões treinadas em base própria (fotos com consentimento, anotadas por especialistas) e os vetores de referência por vetores estimados nessa base.
