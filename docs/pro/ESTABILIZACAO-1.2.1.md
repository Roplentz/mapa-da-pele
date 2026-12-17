# PRO 1.2.1 — validação antes da publicação

Cadastro e recuperação usam o endereço atual do aplicativo com o modo explícito. Só os valores comercial e pesquisa são reconhecidos. Ao abrir o link, o app conserva os parâmetros de autenticação até o processamento pelo cliente. O modo é uma preferência de interface e não concede permissões.

Os índices continuam em 0.8.0 e os parâmetros de captura em 1.2.0. O teste verifica separadamente pouca luz, pouca luz com desfoque, desfoque isolado, inclinação e referência frontal. Uma foto escura pode continuar nítida.

## Conferência em aparelho físico

- [ ] Com conta de teste, verificar se o destino autorizado no Supabase corresponde ao endereço usado e se o modelo de e-mail respeita o retorno. Não enviar dados de pacientes. Não compartilhar o link de confirmação nem tokens.
- [ ] Em Android e iPhone, iniciar cadastro em modo comercial e abrir a mensagem em navegador novo. Conferir domínio, selo Comercial e conclusão do cadastro. Repetir a recuperação de senha e verificar a tela Nova senha.
- [ ] Repetir em Pesquisa e verificar que o retorno mantém Pesquisa. Conferir que o app comercial mantém ocultos os controles exclusivos de IA de pesquisa.
- [ ] Negar a câmera e escolher arquivo. Depois permitir a câmera e conferir orientação, repetição e registro de limitações. Reabrir a sessão e o PDF.
- [ ] Registrar sistema, navegador, versão e resultado sem dados pessoais. Não confundir o histórico do preview com o da produção. Cada endereço usa armazenamento local separado.

O banco simulado testa os endereços solicitados e a abertura em contextos independentes. A entrega do e-mail e a troca de uma credencial real dependem do serviço externo. Configuração do banco e da autenticação permanece com a coordenação.
