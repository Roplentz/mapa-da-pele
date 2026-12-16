# Jornada PRO 1.1 · guia de homologação

A versão de teste usa o endereço do preview. Use uma conta existente e dados fictícios. Os navegadores separam dados por endereço. A ausência do histórico de produção no preview é esperada.

## Atendimento

1. Entre no modo comercial e use **Cadastrar paciente**. Escolha um código exclusivo, sem nome, CPF ou telefone. Confira a identificação, o consentimento aplicável e a ficha.
2. Abra **Nova foto** ou **Câmera** na faixa do paciente. Confira o código antes de revisar e salvar. Fotos iniciadas pelo painel sem paciente exigem escolher ou criar um código ao salvar.
3. Informe o procedimento e, se necessário, uma data posterior para retorno. Esses campos ficam locais. O painel considera a última sessão por data de cada código. Uma nova sessão sem retorno encerra o lembrete anterior. A agenda não envia notificações.
4. Em **Início**, pesquise pelo código, consulte a agenda ou reabra a última sessão. Em **Apresentar**, confira se apenas a foto e os indicadores escolhidos aparecem. Saia da apresentação antes de trocar de paciente.
5. A área de opinião copia o texto para a área de transferência a pedido do profissional. Não inclua dados de pacientes.

## Armazenamento e transição

Cada conta tem uma base local por navegador e endereço. A separação lógica na interface não criptografa o dispositivo. Não compartilhar um perfil de navegador com terceiros. As fotos, as marcações, os campos locais e o backup não são reconstruídos ao entrar em outro aparelho. O indicador de envio registra confirmações locais anteriores de métricas e não representa uma auditoria atual do servidor.

Antes de promover esta versão, na versão anterior, no mesmo aparelho e endereço em que as avaliações foram salvas, confira a titularidade de todos os registros e use **Acompanhamento → Backup completo**. Guarde o arquivo em local protegido. Ele contém fotos. Não anexe ao GitHub. Se os dados forem de profissionais diferentes, não restaure o arquivo inteiro. Solicite separação à coordenação.

A versão 1.1 mantém a base antiga intacta. Quando ela existe no navegador, o painel e o acompanhamento mostram o aviso **Encontramos avaliações salvas antes desta versão**, com o total de sessões e os códigos. As avaliações só são copiadas para a conta depois que o profissional marca a confirmação de que são dele e toca em **Trazer para minha conta**. Códigos que já existem na conta ficam de fora, para não misturar pacientes. A base antiga nunca é apagada. Depois que uma conta traz as avaliações, o aviso não aparece para outras contas do mesmo navegador. **Não são minhas** oculta o aviso só para a conta atual. O backup abaixo continua sendo a forma de levar avaliações para outro aparelho ou endereço. Em produção, entre na conta de destino, confira o perfil e use **Acompanhamento → Restaurar backup** apenas com arquivo autorizado. A restauração antiga exige confirmação de titularidade. A nova versão recusa backups identificados de outra conta e detecta conflitos de códigos e sessões com o histórico local. Confira totais, códigos e uma sessão de cada paciente antes de guardar o original. A restauração em lote não é transacional. Não repetir indiscriminadamente uma importação parcial.

## Antes de publicar

- [ ] Verificar em celular físico o cadastro, a câmera, a revisão, o relatório e a agenda.
- [ ] Conferir em ambiente isolado as permissões do serviço remoto com duas contas de teste, sem dados reais.
- [ ] Ensaiar a transição de backup autorizado e a reversão com dados fictícios. Uma reversão para 1.0 volta a usar a base antiga.
- [ ] Validar os retornos de autenticação no domínio definitivo antes de divulgar cadastro.
