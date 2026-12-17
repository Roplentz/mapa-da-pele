# Face 3D Studio · PRO 1.3.3 experimental

Após analisar uma foto, abra Face 3D. Use Girar ou Mover e a pinça com dois dedos para ajustar o zoom. As vistas de ±45° e ±90° facilitam a inspeção. Frente restaura o enquadramento. A rotação automática pausa com a interação manual. Tela cheia amplia o espaço de trabalho dentro do navegador.

Ajuste o fundo, a transparência da malha e, em relevo, porcelana ou titânio, a direção e a intensidade da luz simulada. A foto mantém a iluminação original. A rotação mostra uma superfície estimada a partir de uma única vista frontal. O perfil é aproximado e a parte posterior não foi capturada. Não use para medições clínicas.

Exportar PNG gera uma imagem local da vista com marcações numeradas, sem incluir o texto das notas. O maior lado tem 2560 pixels. Isso não aumenta o detalhe capturado. Trate a imagem como identificável.

## Homologação e retorno

No celular físico, conferir pinça sem marcas acidentais, rotação, saída da tela cheia, download e reabertura das marcações na mesma sessão. Conferir também Cancelar e Aplicar. Manter a versão em preview até a aprovação.

A branch de retorno `backup/pro-1-3-2-antes-studio` preserva o commit `224b8f91ac9e553294b634965bfef53cab621cef` do PR #20. Para voltar, publique esse commit no mesmo ambiente comercial. Esta atualização não altera o banco de dados.

---

# Face 3D · PRO 1.3.2 experimental

## Retorno à versão 1.3.1

O ponto preservado antes da experiência é a branch [backup/pro-1-3-1-antes-face-3d](https://github.com/Roplentz/mapa-da-pele/tree/backup/pro-1-3-1-antes-face-3d), no [commit 9e5f387](https://github.com/Roplentz/mapa-da-pele/commit/9e5f3878afce6a1ef0820e63f8ebcd15179c06f5). Nenhum arquivo 3D faz parte dessa referência.

- Enquanto o experimento estiver em preview, basta reabrir o [preview da 1.3.1](https://mapa-da-pele-git-codex-pro-1-3-1-pelos-fisio-achei.vercel.app/?modo=comercial). O PR #19 segue independente.
- Se o experimento for integrado, reverter apenas o PR da Face 3D em uma branch nova a partir da versão corrente, conferir o diff e validar o preview antes de integrar. Para reproduzir exatamente a 1.3.1, criar uma branch a partir do commit acima. Não reescrever a main.
- O ponto de retorno guarda o código. Os registros locais pertencem ao navegador, endereço e conta. Fazer backup das sessões na versão em uso antes de mudar de ambiente. As marcações tridimensionais precisam da 1.3.2 para visualização.

## Uso

1. Analisar uma foto frontal e abrir **Face 3D**. Arrastar para girar, usar Frente para recentralizar e Mover para reposicionar após ampliar.
2. Escolher foto, foto com malha ou relevo estimado. Selecionar Ponto ou Traçar. Tocar ou deslizar sobre a face e dar uma descrição à marcação. Girar novamente para conferir o local.
3. Usar Aplicar e salvar a avaliação no acompanhamento. Em uma sessão nova já salva, abrir Face 3D na linha da sessão, revisar e usar Salvar na sessão. Cancelar descarta alterações. Fotografias antigas sem profundidade seguem disponíveis no fluxo 2D.

## O que o aplicativo calcula

A partir do resultado do MediaPipe local, a profundidade relativa é multiplicada pela largura da janela de detecção e pela escala do recorte, preservando a referência usada pelos pontos bidimensionais. A malha usa a triangulação do modelo, com preenchimentos visuais de olhos e abertura labial. A renderização ortográfica em canvas usa um buffer de profundidade e textura da foto corrigida. Cada ponto de uma marcação guarda três índices de vértice e dois pesos baricêntricos. O terceiro é o complemento da soma. Nenhum ponto 3D alimenta os índices 2D ou é enviado ao Supabase.

Pode-se girar a câmera em 360 graus ao redor da superfície estimada. A vista posterior exibe a estrutura sem textura e bloqueia novas marcações. A foto não captura nuca, orelhas inteiras, áreas ocultas, pele sob pelos ou profundidade real de rugas. O relevo é ilustrativo, sem escala métrica ou uso diagnóstico. As notas 3D são independentes das marcações 2D e do PDF.

## Homologação

- [ ] Conferir toque, zoom, rotação, oclusão e fluidez em Android e iPhone.
- [ ] Reabrir duas sessões distintas e conferir salvamento e cancelamento. Testar exportação e restauração do backup em ambiente isolado.
- [ ] Conferir o caminho de retorno ao preview 1.3.1. Manter o experimento separado até aprovação.
