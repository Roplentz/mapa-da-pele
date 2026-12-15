# Roteiro de sprints

Meta: app pronto para coleta piloto ao fim do Sprint 5 e validado ao fim do Sprint 6.

| Sprint | Tema | Situação |
|---|---|---|
| 0 | Protótipo: pontos faciais, 15 zonas, filtros de cor, detecção clássica | ✅ |
| 1 | Cor e pigmentos: correção de cor pela esclera, reflexo, melanina/hemoglobina (Tsumura), Hayashi, ITA°, escala pela íris | ✅ |
| 2 | Modo pesquisa com IA no navegador: SegFormer (pele), U-Net rugas (FFHQ-Wrinkle), U-Net acne (ACNE04/Acne04-v2) | ✅ |
| 3 | Captura padronizada: câmera ao vivo com guia de pose, luz e nitidez; cartela de cores; medidas em mm | ⏳ |
| 4 | Acompanhamento: participantes por código, sessões, alinhamento antes/depois pelos pontos faciais, variação por zona, banco (Supabase) | ⏳ |
| 5 | Dados para pesquisa: exportação por zona e por lesão, versão do algoritmo, TCLE/LGPD, ferramenta de anotação por especialista | ⏳ |
| 6 | Validação: teste-reteste (ICC), concordância com avaliadores (kappa ponderado, Bland-Altman), Dice nas segmentações, recalibração dos índices, relatório para CEP | ⏳ |

## Pendências conhecidas

- Índices 0–100 calibrados em poucas fotos; o modo IA marca rugas mais largas e infla o índice de rugas (recalibrar no Sprint 6).
- Correção de cor trata a esclera como neutra (deixa a pele um pouco fria); a cartela de cores do Sprint 3 resolve.
- ICA de cromóforos cai para os vetores de referência em fotos de baixa resolução.
- Execução dentro do visualizador de artifacts do Claude ainda não confirmada para o modo IA.
