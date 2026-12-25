# Piloto documental isolado — Sprint PRO 1.5 / bloqueador #25

Data: 25/12/2026. Estado: **protótipo de demonstração, não autorizado para venda ou uso com dados reais**.

## Objetivo
Testar a rotina de documentação visual, sem executar ou distribuir no build documental os modelos, vetores e índices do app de pesquisa. O piloto é uma aplicação HTML de demonstração independente; não é a versão comercial de produção e não substitui o app atual.

## Escopo entregue
- Checklist simulado de fotografia (luz, posição, distância, expressão).
- Duas ilustrações idênticas, desenhadas no próprio navegador (não representam tratamento ou mudança clínica).
- Marcação manual por região ou ponto livre, edição independente por sessão, revisão lado a lado.
- Observação fictícia com limite de 200 caracteres e renderização como texto.
- Relatório demonstrativo via diálogo de impressão/PDF, com avisos explícitos.
- Reset integral do estado em memória, sem serviço de rede, upload de imagem, cadastro, banco, analytics, persistência ou cobrança.

## Build segregado
A trilha de pesquisa continua intacta. `tools/build_app.py` e `vercel.json` não são alterados; o novo piloto está fora do diretório app e não será publicado pelo build padrão. O comando abaixo gera somente index.html em diretório novo e não baixa nada:

```sh
python3 tools/build_documental.py --output ./dist-documental
python3 -m http.server -d dist-documental 8000
```

Não configurar domínio nem publicação comercial sem revisão da coordenação. A intenção é usar apenas casos fictícios em teste supervisionado.

## Verificações
- Build independente: executado, contém apenas index.html.
- Teste de lógica: `node tests/ui/teste_documental.mjs` passou; verifica o fluxo em DOM simulado, separação de sessões, observação como texto, reset e impressão explícita; ausência de APIs comuns de rede/persistência.
- Testes automatizados: [51724960606](https://github.com/Roplentz/mapa-da-pele/actions/runs/51724960606) aprovou Chromium em 390×844 e 1366×1000, incluindo PDF de uma página. [51733275338](https://github.com/Roplentz/mapa-da-pele/actions/runs/51733275338) aprovou novamente os dois tamanhos e os perfis emulados Pixel 7 (Chromium) e iPhone 13 (WebKit), incluindo interação por toque, sessões isoladas, reset, acionamento explícito de impressão, zero rede e erros. PDF gerado somente em Chromium; WebKit testou acionamento da impressão, não o diálogo nativo nem exportação. Capturas sintéticas disponíveis nos artefatos da execução. Não equivale a testar aparelhos físicos.
- A regressão completa do app original não foi executada neste ciclo; não se alteraram seus arquivos de runtime, modelo, algoritmo, build, banco ou produção.
- PR #26 continua separado e não foi integrado.

## Critérios para avançar (não cumpridos)
1. Revisão de propriedade intelectual e liberdade de uso, inclusive titularidade do código e de cada ativo do futuro build. O isolamento técnico não substitui revisão jurídica ou regulatória.
2. Aprovar a finalidade exclusivamente documental e os textos de comunicação externa.
3. Homologar o fluxo em desktop e principalmente Android/iOS físicos, inclusive PDF, responsividade e acessibilidade; corrigir falhas. A etapa automatizada foi aprovada, mas a física permanece pendente.
4. Aprovar privacidade e segurança, isolamento entre contas, retenção/exclusão, autenticação, backup e SMTP; alterações de Supabase somente pela coordenação.
5. Só após aprovação, implementar captura de imagens reais localmente e testar com materiais autorizados; não reutilizar dados para treinamento.
6. Selecionar 10 pilotos e medir utilidade, tempo e disposição a pagar; nenhuma venda antes da aprovação formal. PRO 1.6 (IA) e 1.7 (cobrança) ficam condicionados à liberação.

Issues de referência: #9 e #25. Este PR não fecha nenhuma issue.

## Roteiro de homologação física (pendente)

Executar apenas em ambiente de teste autorizado; gerar build segregado pelo comando acima. Não utilizar URL de produção nem imagens ou nomes de pessoas. Registrar dispositivo, versão do sistema e navegador, orientação, duração, resultado e evidência fictícia. Repetir no Chrome Android e Safari iOS; testar também desktop. 

- [ ] Abre em 390 px ou largura nativa, sem rolagem horizontal; textos, botões e aviso legíveis.
- [ ] Checklist bloqueia início até confirmação de todos os itens; navegação e zoom do navegador funcionam.
- [ ] Marca região e ponto livre por toque, desfaz, alterna sessões sem vazamento e retorna ao relatório.
- [ ] Compara duas ilustrações lado a lado; observação fictícia permanece texto literal.
- [ ] Abre diálogo nativo de impressão, salva PDF em Arquivos/Downloads quando disponível, abre PDF e confirma legibilidade, avisos e ausência de recortes; registrar número de páginas.
- [ ] Reset e recarregar eliminam estado; desligar rede após abrir não interrompe fluxo; nenhuma permissão de câmera/galeria solicitada.
- [ ] Testar VoiceOver/TalkBack: rótulos, ordem de foco, leitura dos controles e alternativa por regiões aos pontos livres.

Aceite: todos os itens aprovados nos dois sistemas físicos e desktop, sem falha crítica; registrar limitações específicas, não aprovar por inferência. A coordenação decide liberação separadamente após resolver #25.

## Sprint PRO 1.5.3 — demonstração portátil

A CI gera o build isolado, renomeia o HTML como `Mapa_da_Pele_PRO_Demonstracao.html` e publica o artefato `piloto-documental-portatil` com `SHA256SUMS.txt` após testes aprovados. O pacote contém somente HTML autônomo e checksum, não contém fotos reais, modelos, banco ou segredos. O artefato é de teste, acessível pelo GitHub conforme permissões do repositório; não é deploy público. Baixar, descompactar o artefato e abrir HTML no navegador local. Android/iOS podem abrir HTML como prévia sem executar JavaScript; nesse caso, registrar a limitação e usar o ambiente de teste autorizado ou desktop. Não usar dados reais. Homologação física permanece pendente; seguir o roteiro acima. 
