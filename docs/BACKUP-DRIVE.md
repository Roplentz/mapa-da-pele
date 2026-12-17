# Backup no Google Drive

O profissional conecta a própria conta Google na tela **Conta** e o app grava o backup completo (pacientes, avaliações e fotos) na pasta **Mapa da Pele - backups** do Drive dele.

- **Permissão pedida:** `drive.file`. O app só enxerga os arquivos que ele mesmo criou no Drive; não lê nem altera nenhum outro arquivo. É um escopo não sensível, que não exige verificação do Google.
- **Quando envia:** no botão **Fazer backup agora** e, se a opção estiver marcada, depois de cada avaliação salva. O acesso do Google vale por uma hora; depois disso o app pede um toque ("Backup no Google Drive pendente") para reconectar, porque o navegador só abre a janela do Google a partir de um toque.
- **Arquivos:** um por dia (`mapa-da-pele-backup-AAAA-MM-DD.json`); o do mesmo dia é atualizado. O app guarda os 30 mais recentes e manda os mais antigos para a lixeira do Drive, onde ficam recuperáveis por 30 dias.
- **Restaurar:** **Restaurar do Drive** lista os backups feitos pelo app. A restauração só aceita backup da mesma conta do Mapa da Pele e recusa códigos que já existam no aparelho, para não misturar pacientes. Arquivos colocados no Drive à mão continuam podendo ser restaurados pelo botão **Restaurar backup** do acompanhamento, escolhendo o arquivo no Drive.
- **Rede:** é a única exceção, além do Supabase, à regra de não acessar a internet: `accounts.google.com` (login do Google) e `www.googleapis.com` (API do Drive), carregados só para quem tem o recurso configurado, nunca no visualizador de artifacts do Claude.
- **Privacidade:** o arquivo contém fotos de rosto. Ele fica no Drive pessoal do profissional, sob a responsabilidade dele, como qualquer prontuário. O app não envia fotos ao banco do estudo.

## Configuração (coordenação, uma vez)

1. Em console.cloud.google.com, crie um projeto (ex.: **Mapa da Pele**).
2. Em **APIs e serviços › Biblioteca**, ative a **Google Drive API**.
3. Em **Google Auth Platform**: em **Branding**, preencha nome do app e e-mail de suporte; em **Audience**, escolha **Externo**. Enquanto estiver em **Teste**, adicione como usuários de teste os e-mails Google de quem vai testar (até 100). Para abrir a todos, publique o app; com `drive.file` não há verificação de escopo.
4. Em **Clients › Criar cliente**, escolha **Aplicativo da Web** e, em **Origens JavaScript autorizadas**, inclua:
   - `https://mapa-da-pele-fisio-achei.vercel.app`
   - o endereço da versão de teste, para homologar (ex.: `https://mapa-da-pele-git-pro-backup-drive-fisio-achei.vercel.app`)
   Não é preciso URI de redirecionamento.
5. Copie o **ID do cliente** (termina em `.apps.googleusercontent.com`) e coloque em `GDRIVE.clientId` no `app/index.html`. O ID é público, não é segredo. Para testar antes, ele pode ficar no navegador: `localStorage.setItem('mdp-gdrive-client','<ID>')`.

## Homologação

No celular físico: conectar, fazer backup, salvar uma avaliação e conferir o envio automático, esperar mais de uma hora e conferir o pedido de toque, restaurar num navegador vazio, desconectar. Conferir no Drive a pasta, o arquivo do dia e a lixeira depois de 30 backups.
