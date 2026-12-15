# Protocolo do estudo de validação

Rascunho para o projeto a submeter ao CEP. Ajustar população, local e cronograma.

## Objetivos
1. **Repetibilidade**: estimar a confiabilidade teste-reteste dos índices do Mapa da Pele (rugas, vermelhidão, manchas, textura, brilho, contagens de acne e manchas, ITA°) e a mínima diferença detectável (MDC95).
2. **Validade concorrente**: estimar a concordância entre o app (detecção clássica e IA) e avaliadores especialistas na contagem e localização de lesões de acne, manchas e cicatrizes, no traçado de rugas e no grau de Hayashi.
3. **Confiabilidade entre avaliadores**: concordância entre dois especialistas, que define o teto esperado para o app.

## Desenho
Estudo transversal de confiabilidade e concordância (seguir GRRAS — Kottner et al., 2011 — e, para a parte de IA, as recomendações do CLAIM/STARD-AI).

## Participantes
- Adultos (≥ 18 anos) com e sem queixas de pele do rosto, distribuídos entre os grupos de tom de pele do ITA° (estratificar para não concentrar em peles claras).
- Exclusão: lesões que impeçam a foto frontal, maquiagem definitiva extensa na face, recusa do uso de imagem.

## Tamanho da amostra
Pela precisão do ICC (Bonett, 2002; α = 0,05; 2 medidas por participante), largura total do IC95%:

| ICC esperado | Largura 0,20 | Largura 0,30 |
|---|---|---|
| 0,75 | 75 | 34 |
| 0,85 | 31 | 15 |
| 0,90 | 15 | 8 |

Proposta: **35 participantes** (ICC esperado 0,85, largura 0,20, mais 10% de perdas). Para a concordância com avaliadores, as mesmas 35 primeiras sessões marcadas por 2 avaliadores.

## Procedimentos
1. TCLE (`docs/TCLE_modelo.md`) e código do participante.
2. Preparo e captura conforme `docs/PROTOCOLO_CAPTURA.md`, com cartela de cores em todas as fotos.
3. **Teste-reteste**: duas capturas no mesmo dia, com 10–15 min de intervalo, o participante levanta e se reposiciona entre elas. Salvar as duas sessões com a mesma data (o app forma os pares automaticamente), momentos “Teste” e “Reteste”.
4. Analisar cada foto nos dois modos de detecção (clássica e IA) e salvar ambos, ou fixar um modo para todo o estudo antes de começar.
5. **Marcação**: dois especialistas (AV1, AV2), independentes e cegos para o app (opção padrão) e um para o outro, marcam a sessão “Teste” de cada participante. Um subconjunto de 10 sessões é remarcado pelo AV1 após 2 semanas (confiabilidade intra-avaliador).
6. Exportar o backup completo e rodar `python3 tools/validacao.py backup.json`.

## Desfechos e análise
- ICC(2,1) de concordância absoluta com IC95% (McGraw & Wong, 1996), interpretado por Koo & Li (2016); Bland-Altman (viés e limites de concordância); EPM e MDC95.
- Lesões: pareamento a ≤ 2 mm; sensibilidade, precisão e F1 tendo cada avaliador como referência; ICC das contagens por sessão.
- Grau de Hayashi: kappa ponderado quadrático.
- Rugas: F1 de linhas com tolerância de 1 mm.
- Critérios de aceitação sugeridos (definir antes da coleta): ICC ≥ 0,75 nos índices globais; F1 do app ≥ 80% do F1 entre avaliadores; kappa ponderado ≥ 0,60.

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
