# Métodos

## Pipeline

1. **Pontos faciais**: MediaPipe Face Landmarker (478 pontos 3D, incluindo íris). Recorte do rosto com margem de 7%, reamostrado para 640 px de largura.
2. **Zonas**: sistema de coordenadas do rosto com origem entre os cantos externos dos olhos (pontos 33 e 263). 15 zonas definidas por limites relativos a sobrancelhas, pálpebras, nariz, boca e queixo. Olhos, sobrancelhas, lábios e narinas excluídos; cabelo e sombras removidos por luminância.
3. **Correção de cor**: iluminante estimado nos pixels claros e pouco saturados da esclera (olho sem a íris), com confiança pelo número de pixels e concordância entre os olhos; reserva Shades-of-Gray (p = 6). Adaptação de von Kries preservando a luminância.
4. **Reflexo especular**: V ≥ max(225/255, p98) e saturação < 0,16, ou canal saturado (≥ 250).
5. **Cromóforos**: densidade óptica OD = −ln(RGB linear + 1/255). FastICA (tanh) no plano ortogonal a (1,1,1) estima as direções de melanina e hemoglobina em cada foto; se divergir mais de ~37° dos vetores de referência, usa a referência. Decomposição OD = m·M + h·Hb + s·(1,1,1).
6. **Detecção clássica**
   - Vermelhidão/acne: Hb − média local (σ = W/26) > max(mediana + 3·σ_MAD, 0,07).
   - Manchas: melanina − média local > max(mediana + 3·σ_MAD, 0,10), sem excesso de Hb.
   - Rugas: maior autovalor da Hessiana (σ = 1,6 e 2,8 px), filtro tipo Frangi, no componente de sombreamento; componentes alongados.
   - Textura: |G(0,8) − G(2,4)|; relevo: DoG de escala média (experimental); brilho: fração especular.
7. **Modo pesquisa (IA)**: SegFormer-B0 (CelebAMask-HQ, classes pele e nariz) refina a máscara; U-Net ResNet34 de rugas (entrada 600 px, limiar 0,65); U-Net ResNet34 de acne (escala 5,1 px/mm pela íris, limiar 0,75, área ≥ 4 px). Pesos int8 por canal.
8. **Escalas**: Hayashi por hemiface (clássico: 5/20/50; IA: 13/69/121, calibração do Skinlens no ACNE04). ITA° = atan((L* − 50)/b*) (Chardon et al., 1991). Escala mm pela íris (11,7 mm).

## Referências

- Tsumura N, Haneishi H, Miyake Y. Independent-component analysis of skin color image. *J Opt Soc Am A*. 1999;16(9):2169–76.
- Hayashi N, et al. Establishment of grading criteria for acne severity. *J Dermatol*. 2008;35(5):255–60.
- Chardon A, Cretois I, Hourseau C. Skin colour typology and suntanning pathways. *Int J Cosmet Sci*. 1991;13(4):191–208.
- Frangi AF, et al. Multiscale vessel enhancement filtering. *MICCAI*. 1998.
- Wu X, et al. Joint acne image grading and counting via label distribution learning (ACNE04). *ICCV*. 2019.
- Moon S, et al. Facial wrinkle segmentation for cosmetic dermatology (FFHQ-Wrinkle). *ICPR*. 2024.
- Skinlens (github.com/SyueFa/Skinlens), código MIT.
