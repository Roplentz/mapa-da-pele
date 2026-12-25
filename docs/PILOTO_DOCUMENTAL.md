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
- Teste Playwright de interface fornecido: `python3 tests/ui/teste_documental.py` (instalar Chromium e Playwright conforme AGENTS.md). A execução tentou iniciar Chromium, mas o binário indicado pelo ambiente está ausente; não houve execução de navegador, captura real ou renderização de PDF. Ainda precisa rodar nos dois tamanhos testados e em Android/iOS reais.
- A regressão completa do app original não foi executada neste ciclo; não se alteraram seus arquivos de runtime, modelo, algoritmo, build, banco ou produção.
- PR #26 continua separado e não foi integrado.

## Critérios para avançar (não cumpridos)
1. Revisão de propriedade intelectual e liberdade de uso, inclusive titularidade do código e de cada ativo do futuro build. O isolamento técnico não substitui revisão jurídica ou regulatória.
2. Aprovar a finalidade exclusivamente documental e os textos de comunicação externa.
3. Homologar o fluxo em desktop e em Android/iOS, inclusive PDF, responsividade e acessibilidade; corrigir falhas.
4. Aprovar privacidade e segurança, isolamento entre contas, retenção/exclusão, autenticação, backup e SMTP; alterações de Supabase somente pela coordenação.
5. Só após aprovação, implementar captura de imagens reais localmente e testar com materiais autorizados; não reutilizar dados para treinamento.
6. Selecionar 10 pilotos e medir utilidade, tempo e disposição a pagar; nenhuma venda antes da aprovação formal. PRO 1.6 (IA) e 1.7 (cobrança) ficam condicionados à liberação.

Issues de referência: #9 e #25. Este PR não fecha nenhuma issue.
