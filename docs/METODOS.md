# Métodos

## Versão 0.8.1 experimental · PRO 1.3.1

A máscara de pelos opera localmente sobre a foto frontal recortada com largura de 640 pixels. A estimativa usa contraste e textura. Não identifica com certeza um pelo, não distingue tipos de barba e não reconstrói a pele oculta.

1. Nas zonas 8 a 15 da máscara geométrica de pele, manter o detector de 0.8.0. Candidato quando a diferença absoluta de L* em relação à média local normalizada (σ 3 px) supera 9. Suavizar os candidatos com σ 5 px. Usar densidade acima de 0,27 nas zonas 8–11 e 0,14 nas zonas 12–15.
2. Expandir uma única vez nas bordas. Suavizar a primeira máscara binária com σ 4 px. Incluir um pixel da região permitida se a vizinhança suavizada for pelo menos 0,35 e a densidade de candidatos ultrapassar 75% do limiar da sua zona. Parâmetros experimentais, sem modelo externo.
3. Em **Análise → Barba e bigode**, o profissional pode excluir áreas com pincel e laço ou restaurar pele com a borracha. O diâmetro varia de 6 a 96 pixels da foto recortada. A máscara aceita cobertura de pelo menos 50% do pixel e respeita os recortes de olhos, boca e demais limites geométricos. Há 12 passos de desfazer. Para ampliar toque em 1× e use Mover para navegar. Cancelar descarta as alterações. Restaurar automática retorna à estimativa desta foto.
4. **Recalcular análise** usa a foto em memória, a calibração e o enquadramento originais. A máscara atua antes da compensação de luz e do cálculo de indicadores. Outros filtros, incluindo sombra, continuam ativos após a borracha. A fração exibida usa a área geométrica inicial de pele do rosto como denominador. Não é uma medida de confiança. Zonas com menos de 50 pixels válidos ficam sem índice. Sem as duas bochechas, a comparação de iluminação lateral fica indisponível. Os traçados manuais de rugas são preservados e devem ser revistos se cruzarem pelos.
5. Salve no acompanhamento para manter a máscara aplicada como PNG local. O backup inclui essa camada. Na sessão salva abra a revisão de rugas e selecione **Pelos excluídos** para conferência. Sessões antigas não recebem máscara retroativa. O PNG não integra o envio ao banco. O resumo da exclusão integra os avisos de qualidade já presentes nos relatórios e nas métricas. Os avisos entre sessões com resumos diferentes não asseguram coincidência espacial se os percentuais forem iguais.

### Verificação antes da integração

- Rodar `node tests/ui/teste_pelos.mjs` e o teste de interface com foto frontal autorizada. Os padrões sintéticos verificam a lógica básica e os limites de região.
- No celular, conferir orientação e zoom, pincel, borracha, laço, cancelamento, restauração, recálculo, PDF e reabertura. Repetir sem barba e com barba curta, cheia, grisalha, bigode e cavanhaque em diferentes tons de pele.
- Antes de afirmar ganho de precisão, comparar com máscaras de referência independentes por zona, incluindo sobre-exclusão de pele, subexclusão de pelos e estabilidade dos índices em capturas repetidas. Esta versão não compara automaticamente a interseção da pele visível entre visitas.

## Versão 0.8.0 experimental

Estas alterações prevalecem sobre a descrição anterior. A escala clínica não foi validada para pontos automáticos. No modo comercial o painel, resumo e PDF solicitam revisão. O grau derivado continua armazenado para pesquisa. Não interpretar a contagem como diagnóstico.

- Balanço automático existente com ganhos limitados a 0,75–1,35 sem cartela. Para a máscara de sombras, compensar L* pela diferença entre mediana e fundo local (desfoque normalizado, sigma largura/10), limitada a ±6. Preservar L* original após balanço para ITA e avaliação da assimetria. Não corrige a exposição física.
- Sobrancelhas com traço de exclusão 20 px na largura 640. Nas zonas 8–15, detectar contraste absoluto acima de 9 em L* em relação ao entorno (sigma 3). Excluir densidade suavizada (sigma 5) acima de 0,27 nas zonas 8–11 ou 0,14 nas demais. Heurística sujeita a confusão com textura, lesões e sombra. Pelos uniformes podem permanecer. Conferir máscara turquesa. Os pesos dos modelos permanecem iguais.
- Qualidade resume alertas de captura, não probabilidade de acerto. O painel de validação filtra a versão atual e separa a concordância por detector. Precisão = correspondências / marcações do primeiro avaliador. Sensibilidade = correspondências / marcações do segundo. Denominador zero é indefinido. Não reunir detectores distintos para interpretar o resumo de repetibilidade.

### Protocolo de validação pendente

Congelar parâmetros antes do teste. Usar imagens originais consentidas e amostra independente por participante. Incluir diferentes tons de pele, dispositivos, iluminação e densidades de pelos. Dois especialistas devem marcar independentemente, sem acesso às saídas do algoritmo, e adjudicar divergências antes da comparação. Registrar também regiões excluídas indevidamente e falhas de captura. Comparar versões nas mesmas imagens, com correspondência um a um a 2 mm estimados pela íris. Relatar precisão, sensibilidade, F1, falsos positivos por face, concordância entre especialistas e kappa ponderado do grau. Para índices contínuos usar referências instrumentais adequadas, viés, limites de concordância e repetibilidade. Estimar intervalos de 95% por reamostragem de participantes e estratificar por subgrupo. Definir tamanho amostral e critérios de aceitação antes da coleta. Não usar capturas com sobreposições para aferir desempenho.

## Pipeline

1. **Pontos faciais**: MediaPipe Face Landmarker (478 pontos 3D, incluindo íris), em duas passadas: imagem inteira (ou janelas de 60% e 40% quando o rosto é pequeno na foto) e depois um recorte quadrado de 1,8× o rosto, para pontos mais precisos. Recorte do rosto com margem de 7%, reamostrado para 640 px de largura.
2. **Zonas**: sistema de coordenadas do rosto com origem entre os cantos externos dos olhos (pontos 33 e 263). 15 zonas definidas por limites relativos a sobrancelhas, pálpebras, nariz, boca e queixo. Olhos, sobrancelhas, lábios e narinas excluídos; cabelo e sombras removidos por luminância.
3. **Correção de cor**: com referência na foto, matriz 3×3 por mínimos quadrados em RGB linear entre as 24 amostras medidas (mediana de um quadrado de 44% da célula; amostras saturadas e o preto excluídos) e os valores sRGB publicados da ColorChecker Classic; qualidade pelo ΔE76 médio. Com cartão branco/cinza, von Kries no ponto tocado. Sem referência: iluminante estimado nos pixels claros e pouco saturados da esclera (olho sem a íris), com confiança pelo número de pixels e concordância entre os olhos; reserva Shades-of-Gray (p = 6). Adaptação de von Kries preservando a luminância.
4. **Reflexo especular**: V ≥ 1,3 × mediana de V da pele e saturação < 0,16, ou canal saturado (≥ 250). O índice de brilho usa só o reflexo não saturado; pixels saturados entram no aviso de exposição.
5. **Cromóforos**: densidade óptica OD = −ln(RGB linear + 1/255). FastICA (tanh) no plano ortogonal a (1,1,1) estima as direções de melanina e hemoglobina em cada foto; se divergir mais de ~37° dos vetores de referência, usa a referência. Decomposição OD = m·M + h·Hb + s·(1,1,1). **Validade**: método com base física (Tsumura et al., 1999) e validado em aparelhos de luz controlada e polarizada; em fotos de celular os índices dependem do aparelho, da luz e da correção de cor (Kuzmina et al., 2015). Por isso vermelhidão, manchas e ITA° são apresentados como índices relativos, para acompanhar a mesma pessoa com a mesma captura; validação contra Mexameter e colorímetro no objetivo 4 de `docs/PROTOCOLO_VALIDACAO.md`.
6. **Detecção clássica**
   - Vermelhidão/acne: Hb − média local (σ = W/26) > max(mediana + 3·σ_MAD, 0,07).
   - Manchas: melanina − média local > max(mediana + 3·σ_MAD, 0,10), sem excesso de Hb.
   - Rugas: maior autovalor da Hessiana (σ = 1,6 e 2,8 px), filtro tipo Frangi, no componente de sombreamento; componentes alongados.
   - Textura: |G(0,8) − G(2,4)|; relevo: DoG de escala média (experimental); brilho: fração especular.
7. **Modo pesquisa (IA)**: roda automaticamente depois da análise clássica (opção "Usar IA automaticamente", guardada no navegador). SegFormer-B0 (CelebAMask-HQ, classes pele e nariz) refina a máscara; U-Net ResNet34 de acne (escala 5,1 px/mm pela íris, limiar 0,75, área ≥ 4 px). Pesos int8 por canal.
   - Rugas (v0.7.0): U-Net ResNet34 do Skinlens treinada no FFHQ-Wrinkle, com o mesmo preparo do treino: recorte do rosto direto da foto original (sem a correção pela esclera), 600 px de largura, cor por Shades-of-Gray (p = 6) e limiar 0,65. A máscara das rugas é a pele do SegFormer (classes pele e nariz), não a máscara clássica, que tira sombras escuras e cortava cerca de 25% das rugas marcadas por especialistas. O índice de rugas por zona usa a mesma máscara como denominador.
   - Conferência no FFHQ-Wrinkle (rótulos manuais de Moon et al., 19 fotos da lista de teste oficial, mesma tolerância de 3 px em imagens de 1024 px): detecção clássica Dice 0,21 (sensibilidade 51%); IA na v0.6.0 Dice 0,63 (sensibilidade 77%); IA na v0.7.0 ver `docs/ROADMAP.md`. Parte dessas fotos pode ter entrado no treino do Skinlens (divisão aleatória própria); o Skinlens relata Dice 0,618 no seu grupo de teste separado. A U-Net ResNet50 de rmsandu (Hugging Face) ficou abaixo (Dice 0,54) e o modelo oficial dos autores do FFHQ-Wrinkle exige um mapa de textura como 4º canal, que não é reproduzível no navegador.
8. **Escalas**: Hayashi por hemiface (clássico: 5/20/50; IA: 13/69/121, calibração do Skinlens no ACNE04). ITA° = atan((L* − 50)/b*) (Chardon et al., 1991). Fototipo provável pela foto (só apoio na anamnese): > 55° I; 41–55° II; 28–41° III; 19–28° IV; 10–19° V; ≤ 10° VI, usando a última sessão do participante; alerta quando difere em 2 ou mais classes do questionário (ou do fototipo confirmado). Não substitui o questionário de Fitzpatrick (ITA° e fototipo não são equivalentes: Osto et al., 2022). Avaliação em bases públicas: `tools/avaliar_fototipo.py` (mesmas fórmulas; ICA conferida contra a do app, diferença de 0,000° nas direções) e `notebooks/01_avaliacao_fototipo.ipynb`. Escala mm pela íris (11,7 mm).

## Captura com guia (ao vivo)

Face Landmarker em modo vídeo (~10 checagens/s): largura do rosto 42–78% do quadro; ponta do nariz a menos de 10%/12% do centro; íris ≥ 6 px/mm; giro < 8°, inclinação < 10°, rotação < 6°; blendshapes de piscar < 0,5; luminância linear média de testa e bochechas entre 0,12 e 0,60; < 2% de pixels saturados; diferença entre bochechas < 15%; variância do Laplaciano ≥ 60 num recorte de 192 px. Todos verdes por 1,2 s → captura no tamanho máximo do vídeo (sem espelhamento).

## Conferência da captura (PRO 1.2, parâmetros 1.2.0)

Resume a qualidade da foto em quatro itens, cada um como adequada, atenção ou repetir. Cada item separa o aviso técnico (o que aconteceu e como corrigir) da limitação clínica (o que o resultado deixa de sustentar). Os limites ficam em `CAPTURA` no app e são gravados com a sessão (`captura.versao`); mudar um número exige nova versão.

| Item | Repetir | Atenção |
|---|---|---|
| Pose | giro > 12°, inclinação > 15° ou rotação > 10° (matriz de transformação do MediaPipe) | pose não medida |
| Luz | L* mediana da pele < 38 ou mais de 2% da pele estourada | diferença de L* entre as bochechas > 7 |
| Distância | — | rosto com menos de 380 px de largura na foto original |
| Foco | índice de nitidez < 1,5 | olhos fechados; nitidez baixa com foto escura (não é possível conferir o foco) |

Com algum item em "repetir", salvar exige escolher entre tirar ou escolher outra foto e registrar a limitação. As limitações clínicas vão para a sessão e para a página 1 do relatório.

**Comparação com a avaliação anterior** do mesmo código, ao salvar: as condições são diferentes quando a pose muda mais de 8° em algum eixo, a L* mediana muda mais de 8, a diferença entre os lados muda mais de 6, a fração do quadro ocupada pelo rosto (largura do rosto ÷ largura da foto, indicador de distância e zoom) muda mais de 25%, a nitidez muda mais que o dobro ou o método de correção de cor muda. Sessões anteriores à 1.2 só permitem comparar nitidez e correção de cor. As diferenças ficam registradas na sessão e aparecem como aviso na comparação entre sessões e no relatório de evolução. São limites provisórios, a calibrar com os pares de teste-reteste do protocolo de validação.

## Qualidade da foto analisada

Foco: variância do Laplaciano de L* na pele (limiar provisório 1,5). Olhos: blendshapes de piscar > 0,5 geram aviso. Lesões de acne relatadas também em mm (diâmetro equivalente pela escala da íris).

## Acompanhamento

Sessão salva com: foto do rosto com cor corrigida (JPEG), imagem com marcações, 478 pontos, índices do rosto e das 15 zonas, contagens, ITA°, Hayashi, px/mm, foco, avisos de qualidade, tipo de detecção, correção de cor (ΔE) e versão do algoritmo. Comparação: transformação de similaridade (Umeyama 2D) entre 18 pontos estáveis (cantos dos olhos, dorso e ponta do nariz, testa, laterais do rosto); erro RMS em mm; avisos quando detecção, correção de cor ou versão diferem, ou quando o erro passa de 2 mm. Variação por zona = depois − antes (destaque a partir de ±5 pontos, provisório).

## Evolução por região e procedimento (PRO 1.4)

A série reúne as sessões do mesmo paciente com a mesma expressão, em ordem de data. As fotos aparecem alinhadas à primeira sessão pela mesma similaridade de 18 pontos. Para cada região (rosto inteiro e 15 zonas) e medida, a tabela mostra o valor inicial e o final (primeira e última sessão **com dado**), a diferença (final − inicial) e o número de sessões com dado.

| Regra | Como o app aplica |
|---|---|
| Percentual | Só quando o valor inicial é maior que zero. Com base zero, mostra "base zero" e nenhum percentual. |
| Dado ausente | Sessão sem a zona é lacuna: interrompe a linha do gráfico, aparece como "sem dado" e não entra como zero. |
| Erro de medida | MDC95 da Validação só no rosto inteiro, com as duas sessões na versão do algoritmo em que foi medido e com o mesmo detector. Nas zonas ainda não há MDC validado: nenhuma diferença é classificada. A tabela da 1.4 não usa o limite provisório de 5 pontos. |
| Comparabilidade | Avisa versão do algoritmo, detecção ou correção de cor diferentes, condições de captura diferentes (limites de `CAPTURA.comparar`), expressão sem registro, alinhamento acima de 2 mm e avisos de qualidade. No gráfico, sessão com versão, detecção ou correção de cor diferentes da primeira aparece com ponto vazado. |
| Procedimentos | Lidos da ficha (`mdp_procedimentos`, só os que têm data) e das anotações feitas ao salvar a sessão. São marcados como datas de contexto, filtrados pela região da ficha quando há regiões. Um procedimento na data de uma sessão conta como feito depois da foto. O app nunca atribui a mudança ao procedimento. |

A apresentação ao paciente (modo comercial) mostra as duas fotos alinhadas com controle deslizante, os índices do rosto inteiro antes e depois, os procedimentos do período e um aviso simples quando as condições diferem. Não mostra o código do paciente.

## Marcação por especialista e concordância

Avaliadores identificados por código marcam lesões (centro e diâmetro) e traçam rugas sobre a foto com cor corrigida da sessão, sem ver a detecção do app por padrão. Lesões: pareamento guloso por distância, aceitando pares a até max(2 mm, soma dos raios); F1 = 2·VP/(n₁ + n₂). Rugas: traços rasterizados (0,5 mm) comparados à máscara do app ou de outro avaliador; precisão e sensibilidade com tolerância de 1 mm (dilatação), F1 das duas. Coordenadas exportadas em mm com origem no ponto médio dos cantos externos dos olhos, eixo x ao longo da linha dos olhos.

## Validação

Pares de teste-reteste: duas primeiras sessões do mesmo participante na mesma data. ICC(2,1) de concordância absoluta (dois fatores, efeitos aleatórios, medida única) e IC95% de McGraw & Wong; viés e limites de Bland-Altman; EPM = DP das diferenças/√2; MDC95 = 1,96 × DP das diferenças, gravada no navegador e usada como limiar de destaque na comparação antes/depois (sem dados, 5 pontos). Grau de Hayashi dos avaliadores calculado por hemiface a partir das lesões de acne marcadas (linha média pelo ponto entre os cantos externos dos olhos); kappa ponderado quadrático. Implementações conferidas com o exemplo de Shrout & Fleiss (1979): ICC(2,1) = 0,29 [0,02; 0,76], ICC(3,1) = 0,71.

## Referências

- Tsumura N, Haneishi H, Miyake Y. Independent-component analysis of skin color image. *J Opt Soc Am A*. 1999;16(9):2169–76.
- Hayashi N, et al. Establishment of grading criteria for acne severity. *J Dermatol*. 2008;35(5):255–60.
- Kuzmina I, et al. Study of smartphone suitability for mapping of skin chromophores. *J Biomed Opt*. 2015;20(9):090503.
- Matias AR, et al. Comparison study between Antera 3D, Mexameter and Colorimeter. *Skin Res Technol*. 2015;21(3):346–62.
- Chardon A, Cretois I, Hourseau C. Skin colour typology and suntanning pathways. *Int J Cosmet Sci*. 1991;13(4):191–208.
- Frangi AF, et al. Multiscale vessel enhancement filtering. *MICCAI*. 1998.
- Wu X, et al. Joint acne image grading and counting via label distribution learning (ACNE04). *ICCV*. 2019.
- Moon J, Chung H, Jang I. Facial wrinkle segmentation for cosmetic dermatology: pretraining with texture map-based weak supervision (FFHQ-Wrinkle). *ICPR*. 2024. arXiv:2408.10060.
- Finlayson GD, Trezzi E. Shades of gray and colour constancy. *Color Imaging Conf*. 2004.
- Skinlens (github.com/SyueFa/Skinlens), código MIT.
- Umeyama S. Least-squares estimation of transformation parameters between two point patterns. *IEEE TPAMI*. 1991;13(4):376–80.
