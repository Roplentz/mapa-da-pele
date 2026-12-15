# Roteiro de sprints

Meta: app pronto para coleta piloto ao fim do Sprint 5 e validado ao fim do Sprint 6.

**Próximo passo**: coleta piloto (35 participantes, teste-reteste e marcação por 2 avaliadores), depois recalibração dos limiares e índices na parte de calibração e relato na parte de teste (ver `docs/PROTOCOLO_VALIDACAO.md`).

| Sprint | Tema | Situação |
|---|---|---|
| 0 | Protótipo: pontos faciais, 15 zonas, filtros de cor, detecção clássica | ✅ |
| 1 | Cor e pigmentos: correção de cor pela esclera, reflexo, melanina/hemoglobina (Tsumura), Hayashi, ITA°, escala pela íris | ✅ |
| 2 | Modo pesquisa com IA no navegador: SegFormer (pele), U-Net rugas (FFHQ-Wrinkle), U-Net acne (ACNE04/Acne04-v2) | ✅ |
| 3 | Captura padronizada: câmera com guia (distância, centralização, px/mm, pose, olhos, luz, reflexo, equilíbrio, foco) e captura automática; calibração por cartela de 24 cores (matriz 3×3, ΔE) ou cartão branco; detecção de rosto em duas passadas; foco e olhos na qualidade; tamanho das lesões em mm; protocolo de captura | ✅ |
| 4 | Acompanhamento: participantes por código, sessões salvas no navegador (IndexedDB) com foto corrigida, marcações, pontos e índices versionados; gráfico de evolução; comparação antes/depois alinhada pelos pontos estáveis (Umeyama) com variação por zona e avisos de comparabilidade; exportação CSV (formato longo), backup e restauração; esquema Supabase opcional (`supabase/schema.sql`); brilho relativo à pele e sem pixels estourados | ✅ |
| 5 | Dados para pesquisa: marcação por especialista (acne, manchas, cicatrizes, rugas) com avaliação cega por padrão e concordância imediata com o app e entre avaliadores; lesões e máscara de rugas guardadas na sessão; exportação de lesões em mm no sistema de coordenadas do rosto; modelo de TCLE; publicação na Vercel com acesso protegido (`vercel.json`) | ✅ |
| 6 | Validação: painel no app (pares de teste-reteste automáticos por participante e data; ICC(2,1), viés e MDC95; concordância app × avaliadores e entre avaliadores; kappa ponderado do Hayashi); a comparação antes/depois passa a usar a MDC95 medida; `tools/validacao.py` (IC95%, Bland-Altman, análise por zona, F1 de rugas) conferido com os valores publicados de Shrout & Fleiss; protocolo do estudo com cálculo amostral (`docs/PROTOCOLO_VALIDACAO.md`). **Ferramentas prontas; resultados dependem da coleta.** | 🟡 |

## Pendências conhecidas

- Contagem clássica de acne instável: a mesma foto girada 6° e 5% mais clara passou de 7 para 20 lesões (teste sintético). Usar o modo IA para acne e medir a repetibilidade no Sprint 6.

- Índices 0–100 calibrados em poucas fotos; o modo IA marca rugas mais largas e infla o índice de rugas (recalibrar no Sprint 6).
- Correção de cor pela esclera clareia a pele em relação à cartela (teste sintético: ITA 70–74° pela esclera vs. 53–54° pela cartela). Em pesquisa, usar sempre a cartela.
- Limiares de foco (1,5 na análise; 60 no guia ao vivo) provisórios: calibrar com fotos reais.
- ICA de cromóforos cai para os vetores de referência em fotos de baixa resolução.
- Execução dentro do visualizador de artifacts do Claude ainda não confirmada para o modo IA.
