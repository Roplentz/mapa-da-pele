# Tarefas prontas para o Codex

Cada tarefa é pequena, tem o texto para colar no Codex, o que conta como pronto e como testar. Faça **uma tarefa por vez**, seguindo a fila PRO abaixo. Revise cada pull request antes de juntar na `main` (juntar na `main` publica para os profissionais).

## Fila comercial ativa

Consulte o [roadmap PRO](ROADMAP.md). Os números 2.2 a 3.2 abaixo identificam tarefas antigas reaproveitáveis. Eles não determinam a sequência comercial.

- [ ] [PRO 1.0 · Experiência PRO e painel de atendimento](https://github.com/Roplentz/mapa-da-pele/issues/4)
- [ ] [PRO 1.1 · Cadastro e jornada do paciente](https://github.com/Roplentz/mapa-da-pele/issues/5) — inclui 2.4, 2.5 e 3.2
- [ ] [PRO 1.2 · Captura guiada e padronização](https://github.com/Roplentz/mapa-da-pele/issues/6)
- [ ] [PRO 1.3 · Rugas em repouso e movimento](https://github.com/Roplentz/mapa-da-pele/issues/7)
- [ ] [PRO 1.4 · Evolução por região e procedimento](https://github.com/Roplentz/mapa-da-pele/issues/8)
- [ ] [PRO 1.5 · Relatórios e compartilhamento](https://github.com/Roplentz/mapa-da-pele/issues/9) — inclui 2.2, 2.3 e 3.1
- [ ] [PRO 1.6 · Pele AI com revisão profissional](https://github.com/Roplentz/mapa-da-pele/issues/10)
- [ ] [PRO 1.7 · Planos e operação comercial](https://github.com/Roplentz/mapa-da-pele/issues/11)
- [ ] [PRO 2.0 · Modelos próprios e validação independente](https://github.com/Roplentz/mapa-da-pele/issues/12)

### Primeira execução · PRO 1.0

- [ ] **1.0-A · Linha de base.** Ler AGENTS.md e testar entrada, análise, revisão e histórico nos dois modos. Registrar passos e tempos com dados fictícios. Preservar 2.1.
- [ ] **1.0-B · Painel.** Exibir atalhos para iniciar e retomar, histórico por código e totais locais. Testar estados vazio, carregando, indisponível e populado. Não somar dados locais e remotos da mesma sessão.
- [ ] **1.0-C · Interface.** Aplicar estilos somente ao modo comercial. Testar menu recolhível, barra inferior e ferramentas de foto com alvos de toque de pelo menos 44 px. Manter a navegação por teclado.
- [ ] **1.0-D · Apresentação.** Permitir mostrar apenas a sessão selecionada com a marca da clínica. Ocultar notas internas, outros pacientes e administração. Sair sem perder o trabalho.
- [ ] **1.0-E · Homologação.** Repetir os testes em 390 × 844 e 1366 × 1000, testar em celular físico e revisar o modo Pesquisa. Anexar os resultados à issue #4 sem dados pessoais.

Preservar o algoritmo, as sessões existentes e o banco compartilhado neste ciclo. A fila histórica a seguir mantém os textos de implementação para uso na versão indicada.

## Como usar

1. No ChatGPT, abra o Codex e conecte o repositório `Roplentz/mapa-da-pele`.
2. Na configuração do ambiente, use como script de preparação:
   ```bash
   pip install playwright && python3 -m playwright install --with-deps chromium && python3 tools/build_app.py
   ```
   O build baixa as bibliotecas do app, então o ambiente precisa de internet na preparação.
3. Cole o texto da tarefa. O Codex lê o `AGENTS.md` sozinho, mas o texto já começa lembrando.
4. Quando o pull request aparecer, abra a versão de teste da Vercel (link no pull request), teste no celular e no computador e só então junte.
5. Marque a tarefa como feita aqui (troque `[ ]` por `[x]`) no mesmo pull request.

O que **não** dar ao Codex: banco de dados (Supabase), troca dos modelos de IA, mudanças nos índices. Isso fica com o coordenador.

---

## Referência histórica · Sprint 2 — versão comercial: acabamento para os testes com profissionais

### [x] 2.1 Esconder ferramentas de pesquisa no modo comercial

> Leia o AGENTS.md. No modo comercial (`MODO=='comercial'`), esconda o que só serve ao estudo: os botões "Exportar lesões (CSV)" (`#bLes`) e "Validação" (`#bVal`) no acompanhamento, o botão "Marcar" de cada sessão (anotação por especialista, `data-ann`) e a seção `#annsec`. Use a classe `so-pesquisa` que já existe. No modo pesquisa nada muda. Acrescente conferências em `tests/ui/teste_basico.py` para os dois modos.

Pronto quando: no modo comercial esses itens não aparecem (computador e celular); no modo pesquisa continuam iguais; o teste passa.

### [ ] 2.2 Compartilhar o PDF pelo celular

> Leia o AGENTS.md. No diálogo do relatório em PDF (`#pdfdlg`), acrescente o botão "Compartilhar" ao lado de "Gerar PDF". Ele monta o mesmo PDF e usa `navigator.share({files:[arquivo]})` quando `navigator.canShare` aceitar arquivos (assim o profissional manda pelo WhatsApp). Onde não houver suporte, o botão não aparece. Se a pessoa cancelar o compartilhamento, não mostre erro. Não mude o conteúdo do PDF.

Pronto quando: no celular aparece "Compartilhar" e abre a folha de compartilhamento; no computador sem suporte o botão some; "Gerar PDF" continua funcionando; o teste passa.

### [ ] 2.3 Observações do profissional no relatório

> Leia o AGENTS.md. No diálogo do PDF, acrescente o campo opcional "Observações para o cliente" (até 300 caracteres, `textarea`, não fica salvo). Se preenchido, imprima na página 1 do relatório de avaliação e na página 2 do relatório de evolução, com o título "Observações do profissional", sem passar do rodapé. Quebre as linhas com a função `relParagrafo` que já existe. Mostre o contador de caracteres.

Pronto quando: o texto aparece no PDF sem sobrepor nada, inclusive com 300 caracteres; vazio, o PDF fica como hoje; o teste gera um PDF com observação.

### [ ] 2.4 Botão "Dar opinião" para quem está testando

> Leia o AGENTS.md. Crie a constante `LINK_OPINIAO` no início do script (texto vazio por padrão). Se tiver um endereço, mostre no modo comercial o botão "Dar opinião sobre o app" no menu lateral (computador) e na tela Conta (celular), abrindo o endereço em nova aba (`target="_blank" rel="noopener"`). Se estiver vazio, nada aparece. No modo pesquisa não aparece.

Pronto quando: com a constante vazia, nada muda; com um endereço, o botão aparece só no modo comercial e abre o formulário. Depois o coordenador coloca o link do formulário dele.

### [ ] 2.5 Lembrete de reavaliação

> Leia o AGENTS.md. Ao salvar uma sessão (`openSave`), acrescente o campo opcional "Reavaliar em" com as opções: sem lembrete, 15, 30, 60 e 90 dias. Guarde na sessão como `reavaliarEm` (data no formato AAAA-MM-DD) — o campo fica só no navegador, não envie ao banco. No acompanhamento, mostre no botão de cada participante "reavaliação vencida" (cor de aviso) ou "reavaliar em DD/MM", usando a sessão mais recente. Não mude a estrutura das sessões antigas: sessões sem o campo continuam funcionando, e o backup e a restauração precisam levar o campo novo.

Pronto quando: o lembrete aparece e vence na data certa; sessões antigas abrem sem erro; backup e restauração preservam o campo; o teste passa.

---

## Referência histórica · Sprint 3 — melhorias maiores (só depois do Sprint 2 validado)

### [ ] 3.1 Texto de verdade no PDF

> Leia o AGENTS.md. Hoje cada página do PDF é uma imagem JPEG (`montarPDF`). Mude para que os textos sejam texto do PDF (selecionável e com busca), mantendo fotos e barras como imagem. Sem bibliotecas da internet: se precisar de uma biblioteca, ela tem que ser baixada pelo `tools/build_app.py` e servida pelo próprio app, como as outras, com licença MIT ou Apache. O visual tem que ficar igual ao atual (compare as capturas antes e depois) e os acentos do português têm que sair corretos.

### [ ] 3.2 Tela de boas-vindas para profissionais novos

> Leia o AGENTS.md. Na primeira vez que um profissional entra (guardar em `localStorage`), mostre 3 cartões curtos: como tirar a foto (frente, luz uniforme, sem maquiagem, cabelo preso), como salvar e reavaliar o cliente, e como gerar o relatório com a sua marca. Botões "Pular" e "Próximo". Dá para abrir de novo pela tela Conta.

---

## Fora do Codex (coordenador ou Claude)

- Modelos de rugas e acne com licença de uso comercial (hoje o modo comercial usa a detecção clássica, fraca para rugas).
- Qualquer mudança no banco: lista de espera, planos e pagamento, campos novos.
- E-mail próprio (SMTP) no Supabase antes de divulgar o cadastro.
