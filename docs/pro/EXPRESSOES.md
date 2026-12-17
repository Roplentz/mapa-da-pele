# PRO 1.3 — Rugas em repouso e movimento

## Como fazer a sequência

1. No acompanhamento, selecione o código e a data. Para iniciar sem histórico, escolha a expressão na análise da primeira foto e salve com o código correto.
2. Faça uma captura por etapa, mantendo distância, posição da câmera e iluminação. Comece em repouso e siga com elevação das sobrancelhas, franzimento, sorriso e projeção labial. A etapa selecionada mostra a orientação. O profissional identifica a expressão e pode corrigi-la antes de salvar.
3. Na revisão, use o traçado, a régua e a borracha. Para uma linha, indique a região, o lado anatômico do paciente e a classificação profissional. Azul representa a detecção automática, verde o traçado manual e amarelo a régua ou a seleção. A seleção da pose por si só não classifica rugas.
4. Salve e siga para a próxima etapa pendente. Para revisar, escolha uma etapa salva e use **Revisar traçados**. O atalho abre a última foto da expressão naquele dia. As anteriores permanecem na tabela. A sessão só é modificada ao salvar a revisão.

## Regras e limites

- Cada foto tem identificador próprio e guarda localmente a expressão. O agrupamento usa conta, código e data. Duas consultas do mesmo código no mesmo dia compartilham a sequência. O painel agrupa essas fotos ao contar retornos e mantém o total de fotos salvas.
- Uma etapa pendente indica falta de foto. A classificação estática, dinâmica ou mista é manual. A versão não estima densidade, profundidade nem resposta ao tratamento.
- O gráfico, a conferência de condições e a evolução usam a mesma expressão. Pares incompatíveis ficam sem comparação e sem PDF de evolução. Duas fotos sem expressão registrada conservam a comparação antiga com aviso para verificar a pose. Nenhuma sessão antiga é convertida em repouso.
- Os CSVs de métricas e lesões ganham a coluna expressao após momento. Valor vazio significa expressão não registrada. Os PDFs identificam a expressão quando informada. Os dados novos não são enviados ao Supabase. O índice de análise segue em 0.8.0 e os parâmetros de captura em 1.2.0.

## Homologação

O teste local reutiliza uma foto de referência com cinco rótulos e marcações diferentes para conferir persistência e isolamento. Isso não testa a execução das expressões por uma pessoa.

- [ ] Em Android e iPhone, usar conta de teste, obter autorização e realizar as cinco expressões com a câmera. Conferir o lado anatômico na câmera frontal e na traseira.
- [ ] Negar câmera e escolher arquivo. Trocar a data e conferir as pendências. Repetir uma foto sem apagar a anterior.
- [ ] Reabrir o aplicativo, revisar e exportar. Verificar que o PDF identifica a expressão e que duas expressões diferentes não geram evolução.
- [ ] Confirmar o retorno por e-mail do PR #17 antes de integrar. O preview e a produção têm históricos locais separados.
