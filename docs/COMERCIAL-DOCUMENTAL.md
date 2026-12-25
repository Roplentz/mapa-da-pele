# Proposta — PRO comercial documental (issue #25)

Levantamento técnico e proposta de escopo para o bloqueio de lançamento registrado na issue #25. Não altera `app/index.html`; é a base para a decisão da coordenação (itens 1 e 3 do checklist da issue).

## Achado: `REF` não é só reserva do ICA

`chromoBasis` (`app/index.html`, função que decompõe a foto em melanina e hemoglobina por ICA) usa a constante `REF` — os vetores de melanina/hemoglobina do Skinlens (FFHQ, CC BY-NC-SA, uso não comercial) — em três pontos, não só como reserva:

1. **Reserva** quando há poucos pixels válidos, pouca variação de cor, ou quando o ICA diverge mais de ~37° da referência (`fallback(...)`, as três chamadas em `chromoBasis`).
2. **Orientação e sinal** das direções encontradas pelo ICA nesta foto: `cos(m,REF.mel)`, `cos(h,REF.hb)` decidem qual direção do ICA é melanina e qual é hemoglobina, e viram o sinal de cada uma.
3. **Teste de estabilidade**: a foto só aceita o resultado do ICA se `cos(m,REF.mel)` e `cos(h,REF.hb)` forem ≥ 0,8; abaixo disso cai na reserva.

Ou seja, **toda foto, em todo modo, usa `REF`** — direto na reserva, ou para orientar e validar o ICA mesmo quando ele "funciona". Ocultar os modelos ONNX no `modo comercial` não remove essa dependência: ela está na decomposição de cor que roda sempre, com ou sem IA.

### Cadeia de dependência (o que usa a matriz `cb.inv` de `chromoBasis`)

| Direto | Também depende (via `Sh`/`Lsh`, o componente de sombreamento) |
|---|---|
| Visualização "Melanina" (`Mel`) | Textura (`tex`, energia de alta frequência de `Lsh`) |
| Visualização "Hemoglobina" (`Hb`) | Relevo / cicatrizes (`dog`, DoG de `Lsh`) |
| Contagem de vermelhidão/acne (de `Hb`) | Rugas clássicas (filtro de Frangi no componente de sombreamento, isto é, `Sh`) |
| Contagem de manchas (de `Mel`) | |
| Grau de Hayashi clássico (deriva da contagem de acne) | |

**Independente de `REF`** (hoje já seguro para uso comercial, sem mudança): 478 pontos faciais (MediaPipe), as 15 zonas (geometria), correção de cor (ColorChecker / esclera), ITA° e fototipo provável (Lab, `L*`/`b*`), brilho especular (`V`/`SAT` da foto com gama, não de `Sh`), máscara de pelos/barba e bigode (heurística local, sem `REF` nem modelo externo), e toda marcação manual feita pelo profissional (lesões, traçados de ruga).

## O que a proposta do plano de lançamento já previa

O plano de Sprint 1.5.4 já diz: primeira versão comercial com "fotografias padronizadas, marcações profissionais, comparação visual, histórico e relatórios personalizados. **Sem índices automáticos não liberados.**" Este levantamento mostra, com precisão de código, que **índice automático não liberado = qualquer um dos seis da tabela acima** — hoje isso é vermelhidão/acne, manchas, rugas clássicas, textura, relevo/cicatrizes, Hayashi clássico e as visualizações de Melanina/Hemoglobina. O resto (captura, zonas, cor, ITA°, brilho, pelos, marcação manual) pode ficar.

## Proposta de escopo — v1 comercial documental

**Mantém:** captura com guia e conferência de qualidade; 478 pontos e 15 zonas; correção de cor; ITA°/fototipo (dado de contexto, não é "índice de lesão" — mas fica à coordenação decidir se entra já ou só depois do protocolo de validação); brilho especial; máscara de pelos/barba e bigode; marcação manual de lesões e rugas pelo profissional; comparação visual entre sessões (fotos alinhadas, com ou sem controle deslizante); histórico/acompanhamento; procedimentos na ficha; relatórios e apresentação ao paciente — desde que baseados em marcação manual e fotos, não nos seis índices automáticos.

**Tira (até ter vetores/modelos próprios validados):** contagem automática de vermelhidão/acne, manchas, rugas clássicas, textura, relevo/cicatrizes; grau de Hayashi automático; visualizações de Melanina e Hemoglobina; qualquer número ou percentual derivado desses seis no painel, PDF ou apresentação ao paciente.

Isso não é uma trava nova: o `modo comercial` já pede revisão manual da triagem (ver `MODO==='comercial'?'revisão necessária':...` no código) e já esconde os controles de IA. A lacuna é que a *contagem clássica* (sem IA) continua rodando e aparecendo no painel/PDF mesmo em revisão — a proposta fecha essa lacuna.

## Proposta técnica de separação (item 4 da issue)

**Opção A — gate em runtime (recomendada para a v1).** Não calcular (ou não exibir) os seis índices da tabela quando `MODO==='comercial'`: a função já sabe o modo; é questão de não chamar os passos que dependem de `cb.inv`/`Mel`/`Hb` nesse modo, ou de calcular e nunca renderizar/exportar. Reversível, não precisa de dois builds, e não mexe em `REF` nem em licença — só em o que o modo comercial mostra. Precisa de revisão cuidadosa de todo ponto do painel, do PDF e da apresentação ao paciente que hoje lê esses seis campos (ver "Cadeia de dependência" acima para os pontos de partida no código).

**Opção B — build sem a cadeia de cromóforos no bundle comercial.** Separar `app/index.html` em duas variantes (comercial sem a função `chromoBasis` e o que dela depende; pesquisa com tudo) ou carregar esse trecho sob demanda. Resolve de forma mais definitiva (o código nem existe no bundle comercial), mas custa manter dois builds/variantes sincronizados. Faz sentido reavaliar quando houver vetores próprios para substituir `REF` — nesse ponto a Opção A deixa de ser necessária e a distinção comercial/pesquisa volta a ser só sobre os modelos de IA, como já é hoje.

## Fora do escopo deste documento

Fica com a coordenação, sem decisão aqui: finalidade pretendida e enquadramento Anvisa (item 1 da issue); autorização de dados, validação e desempenho por fototipo para modelos/vetores próprios (item 5); revisão de SMTP, projeto Supabase dedicado, isolamento entre clínicas, retenção e exclusão (item 6); homologação em Android/iOS/desktop com dados fictícios, sem cobrança antes do aceite (item 7, parcialmente avançado no piloto documental do PR #27).
