# Protocolo do estudo de validação

Rascunho para o projeto a submeter ao CEP. Ajustar população, local e cronograma.

## Objetivos
1. **Repetibilidade**: estimar a confiabilidade teste-reteste dos índices do Mapa da Pele (rugas, vermelhidão, manchas, textura, brilho, contagens de acne e manchas, ITA°) e a mínima diferença detectável (MDC95).
2. **Validade concorrente**: estimar a concordância entre o app (detecção clássica e IA) e avaliadores especialistas na contagem e localização de lesões de acne, manchas e cicatrizes, no traçado de rugas e no grau de Hayashi.
3. **Confiabilidade entre avaliadores**: concordância entre dois especialistas, que define o teto esperado para o app.
4. **Validade de critério dos índices de pigmento**: concordância dos índices de vermelhidão (hemoglobina), manchas (melanina) e do ITA° do app com instrumentos de referência (reflectância de banda estreita e colorímetro), e sua capacidade de detectar mudança conhecida (responsividade), separadamente por tom de pele.

5. **Estimativa do fototipo pela foto**: concordância entre o fototipo sugerido pela foto (ITA° com cartela) e o fototipo de Fitzpatrick (questionário de 10 itens e confirmação do profissional), e desenvolvimento de um classificador próprio a partir dos dados do estudo.

> Por que este objetivo: a separação de melanina e hemoglobina pela cor da foto (Tsumura et al., 1999) tem base física e foi validada em equipamentos com luz controlada e polarizada (RBX/VISIA, Antera 3D; Matias et al., 2015), mas não em fotos de celular. Em celulares, os índices variam entre aparelhos e com os ajustes automáticos da câmera (Kuzmina et al., 2015), e o ITA° calculado por câmera pode concordar mal entre aparelhos mesmo com a cor corrigida, sobretudo em peles mais escuras. Até este objetivo ser cumprido, o app apresenta esses índices como **relativos**: servem para acompanhar a mesma pessoa com a mesma forma de captura e não medem concentração nem comparam pessoas.

## Desenho
Estudo transversal de confiabilidade e concordância (seguir GRRAS — Kottner et al., 2011 — e, para a parte de IA, as recomendações do CLAIM/STARD-AI).

## Participantes
- Adultos (≥ 18 anos) com e sem queixas de pele do rosto, distribuídos entre os grupos de tom de pele do ITA° (estratificar para não concentrar em peles claras). Para o objetivo 4, recrutar pelo menos 10 participantes em cada faixa: clara (ITA° > 41), intermediária (10° a 41°) e morena/escura (< 10°), medidas pelo colorímetro.
- Exclusão: lesões que impeçam a foto frontal, maquiagem definitiva extensa na face, recusa do uso de imagem.

## Tamanho da amostra
Pela precisão do ICC (Bonett, 2002; α = 0,05; 2 medidas por participante), largura total do IC95%:

| ICC esperado | Largura 0,20 | Largura 0,30 |
|---|---|---|
| 0,75 | 75 | 34 |
| 0,85 | 31 | 15 |
| 0,90 | 15 | 8 |

Proposta: **35 participantes** (ICC esperado 0,85, largura 0,20, mais 10% de perdas). Para a concordância com avaliadores, as mesmas 35 primeiras sessões marcadas por 2 avaliadores.

Objetivo 4: com 35 participantes e 4 pontos por pessoa (140 pares), uma correlação esperada de 0,70 fica estimada com IC95% de cerca de ±0,09 na amostra toda e de cerca de ±0,15 em cada faixa de tom (≈ 40 pares). Se a análise por faixa for desfecho principal, ampliar para 45 participantes (15 por faixa).

## Procedimentos
1. TCLE (`docs/TCLE_modelo.md`) e código do participante.
2. Preparo e captura conforme `docs/PROTOCOLO_CAPTURA.md`, com cartela de cores em todas as fotos.
3. **Teste-reteste**: duas capturas no mesmo dia, com 10–15 min de intervalo, o participante levanta e se reposiciona entre elas. Salvar as duas sessões com a mesma data (o app forma os pares automaticamente), momentos “Teste” e “Reteste”.
4. Analisar cada foto nos dois modos de detecção (clássica e IA) e salvar ambos, ou fixar um modo para todo o estudo antes de começar.
5. **Marcação**: dois especialistas (AV1, AV2), independentes e cegos para o app (opção padrão) e um para o outro, marcam a sessão “Teste” de cada participante. Um subconjunto de 10 sessões é remarcado pelo AV1 após 2 semanas (confiabilidade intra-avaliador).
6. Exportar o backup completo e rodar `python3 tools/validacao.py backup.json`.
7. **Instrumentos de referência (objetivo 4)**, logo depois da foto “Teste”, sala a 20–24 °C, participante sentado há 15 min, sem maquiagem nem protetor solar:
   - **Pontos**: centro da testa, malar direita, malar esquerda e mento, marcados com um adesivo de 5 mm retirado antes da foto (posição registrada em foto auxiliar). Três leituras por ponto; usar a média.
   - **Reflectância de banda estreita** (Mexameter MX-18 ou equivalente): índice de eritema (E) e de melanina (M).
   - **Colorímetro** (Chroma Meter CR-400 ou espectrofotômetro equivalente, iluminante D65, observador 2°): L*, a*, b* e ITA°.
   - Pressão mínima da sonda (sem empalidecer a pele) e o mesmo examinador em todo o estudo.
8. **Fototipo (objetivo 5)**: questionário de Fitzpatrick e confirmação do profissional na anamnese, preenchidos **sem ver** a sugestão da foto (o profissional preenche antes de abrir a análise ou com o painel lateral recolhido). A sugestão e o alerta de discordância do app ficam registrados para análise posterior.
9. **Cartela × branco dos olhos**: em cada foto “Teste”, analisar duas vezes, com a correção pela cartela e sem ela (branco dos olhos), para medir o erro da correção sem cartela.
10. **Responsividade (subamostra de 12 participantes, a definir com o CEP)**: eritema induzido por nicotinato de metila tópico (ou outro estímulo padronizado aprovado) numa área da região malar; foto e Mexameter antes e 20 min depois. Para melanina, acompanhar participantes que farão clareamento ou que se expõem ao sol sazonalmente (sessões a cada 4 semanas).

## Desfechos e análise
- ICC(2,1) de concordância absoluta com IC95% (McGraw & Wong, 1996), interpretado por Koo & Li (2016); Bland-Altman (viés e limites de concordância); EPM e MDC95.
- Lesões: pareamento a ≤ 2 mm; sensibilidade, precisão e F1 tendo cada avaliador como referência; ICC das contagens por sessão.
- Grau de Hayashi: kappa ponderado quadrático.
- Rugas: F1 de linhas com tolerância de 1 mm.
- Critérios de aceitação sugeridos (definir antes da coleta): ICC ≥ 0,75 nos índices globais; F1 do app ≥ 80% do F1 entre avaliadores; kappa ponderado ≥ 0,60.
- **Índices de pigmento (objetivo 4)**:
  - Vermelhidão do app × E e a*; manchas/melanina do app × M e L*: correlação de Spearman ponto a ponto (modelo misto com participante como efeito aleatório, por haver 4 pontos por pessoa) e calibração por regressão de Deming, já que as escalas são diferentes.
  - ITA° do app × ITA° do colorímetro (mesma unidade): ICC(2,1) de concordância absoluta e Bland-Altman.
  - Tudo repetido por faixa de tom de pele e para cartela × branco dos olhos.
  - Responsividade: média padronizada da resposta (SRM) do app e do Mexameter ao estímulo; a mudança do app deve superar a sua MDC95.
  - Critérios sugeridos: ρ ≥ 0,70 para melanina e ≥ 0,60 para eritema em cada faixa de tom; ITA° com ICC ≥ 0,75 e viés ≤ 5°; SRM do app ≥ 0,8. Se uma faixa de tom não atingir o critério, o app passa a avisar que o índice não é confiável naquela faixa.
  - Limitação: o app mede a média da zona e as sondas medem um círculo de ~5 mm; antes da coleta, o app ganhará uma ferramenta para ler o índice num círculo de 5 mm no ponto marcado.

- **Fototipo (objetivo 5)**:
  - Conversão fixa do app (ITA° → fototipo: > 55° I; 41–55° II; 28–41° III; 19–28° IV; 10–19° V; ≤ 10° VI) × questionário: kappa ponderado quadrático, acerto exato e acerto com tolerância de ± 1 classe; matriz de confusão por faixa de tom.
  - Classificador próprio: regressão logística ordinal com ITA°, L*, b* e índice de melanina da foto (com cartela) como preditores e o fototipo do questionário como desfecho; validação cruzada com 10 partes dentro da parte de calibração e resultado final só na parte de teste (ver Recalibração).
  - Critério sugerido para o app passar a mostrar a estimativa como classificação (e não só como apoio): kappa ponderado ≥ 0,60 e acerto ± 1 classe ≥ 90%, em todas as faixas de tom. Abaixo disso, a foto continua só como apoio e alerta de discordância.
  - **Etapa prévia (antes da coleta)**: `notebooks/01_avaliacao_fototipo.ipynb` roda a mesma conversão em bases públicas com fototipo rotulado (PAD-UFES-20, brasileira; SCIN, com fototipo de dermatologista, autorrelato e escala Monk) e estima limiares recalibrados. Os limiares do app só mudam depois de confirmados na coleta com cartela.
  - Limitação esperada: a cor mede a pigmentação constitutiva, não a reação ao sol; a literatura mostra correlação de fraca a forte entre ITA° e Fitzpatrick (Osto et al., 2022; Mayrovitz et al., 2024; Groh et al., 2022).

## Recalibração (depois da coleta)
1. Dividir os participantes em calibração (≈ 60%) e teste (≈ 40%).
2. Na parte de calibração, ajustar os limiares de detecção e as constantes dos índices 0–100 para maximizar o F1 contra os avaliadores e a repetibilidade.
3. Relatar os resultados finais só na parte de teste, com a versão do algoritmo congelada (registrada em cada sessão).

## Referências
- Bonett DG. Sample size requirements for estimating intraclass correlations with desired precision. Stat Med. 2002;21(9):1331–5.
- Kottner J, et al. Guidelines for Reporting Reliability and Agreement Studies (GRRAS). J Clin Epidemiol. 2011;64(1):96–106.
- McGraw KO, Wong SP. Psychol Methods. 1996;1(1):30–46.
- Koo TK, Li MY. J Chiropr Med. 2016;15(2):155–63.
- Hayashi N, et al. J Dermatol. 2008;35(5):255–60.
- Tsumura N, Haneishi H, Miyake Y. Independent-component analysis of skin color image. J Opt Soc Am A. 1999;16(9):2169–76.
- Clarys P, et al. Skin color measurements: comparison between three instruments: the Chromameter, the DermaSpectrometer and the Mexameter. Skin Res Technol. 2000;6(4):230–8. doi:10.1034/j.1600-0846.2000.006004230.x
- Matias AR, et al. Skin colour, skin redness and melanin biometric measurements: comparison study between Antera 3D, Mexameter and Colorimeter. Skin Res Technol. 2015;21(3):346–62. doi:10.1111/srt.12199
- Kuzmina I, et al. Study of smartphone suitability for mapping of skin chromophores. J Biomed Opt. 2015;20(9):090503. doi:10.1117/1.JBO.20.9.090503
- Del Bino S, Bernerd F. Variations in skin colour and the biological consequences of ultraviolet radiation exposure. Br J Dermatol. 2013;169 Suppl 3:33–40. doi:10.1111/bjd.12529
- Chardon A, Cretois I, Hourseau C. Skin colour typology and suntanning pathways. Int J Cosmet Sci. 1991;13(4):191–208.
- Osto M, et al. Individual typology angle and Fitzpatrick skin phototypes are not equivalent in photodermatology. Photochem Photobiol. 2022;98(1):127–9. doi:10.1111/php.13562
- Mayrovitz HN, et al. Epidermal and dermal hydration in relation to skin color parameters. Skin Res Technol. 2024;30(8):e70028. doi:10.1111/srt.70028
- Groh M, et al. Towards transparency in dermatology image datasets with skin tone annotations by experts, crowds, and an algorithm. Proc ACM Hum-Comput Interact (CSCW). 2022;6. doi:10.1145/3555634
- Preprint (2025, sem revisão por pares) sobre concordância de ITA°, índice de melanina e de eritema entre câmeras de celular, tablet e DSLR após correção de cor: arXiv:2512.21988.
