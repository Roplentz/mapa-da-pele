# Mapa da Pele

**Versão 0.9.0 · Planejamento comercial PRO**

[Roadmap e proposta comercial](docs/ROADMAP.md) · [Fila de desenvolvimento](docs/TAREFAS_CODEX.md) · [Primeiro sprint PRO](https://github.com/Roplentz/mapa-da-pele/issues/4) · [Protocolo de validação](docs/PROTOCOLO_VALIDACAO.md)

O modo comercial reúne captura, revisão manual de rugas, comparação de sessões e relatórios. O modo Pesquisa mantém as ferramentas de validação. Os planos e versões futuras estão em avaliação.

Análise da pele do rosto a partir de uma foto, feita inteiramente no navegador. A imagem não sai do aparelho.

O app encontra 478 pontos faciais (MediaPipe), divide o rosto em 15 zonas e mede:

- **linhas e rugas**: filtro de cristas (Hessiana) no componente de sombreamento ou U-Net (modo pesquisa)
- **vermelhidão e acne**: mapa de hemoglobina; acne contada por hemiface e graduada pela escala de Hayashi
- **manchas**: excessos locais de melanina
- **textura, relevo (experimental) e brilho/oleosidade**
- **tom de pele** (ITA°) e **qualidade da foto** (resolução, pose, exposição, luz, foco, olhos, escala pela íris)
- **acompanhamento**: participantes por código, sessões no navegador, evolução, comparação antes/depois alinhada, exportação CSV e backup
- **marcação por especialista**: avaliação cega, concordância com o app e entre avaliadores, exportação de lesões
- **captura padronizada**: câmera com guia e captura automática; calibração de cor por cartela de 24 cores ou cartão branco (ver `docs/PROTOCOLO_CAPTURA.md`)

Projeto de pesquisa de Prof. Dr. Rodrigo Della Méa Plentz (UFCSPA).

## Como rodar

```bash
python3 tools/build_app.py          # baixa MediaPipe, ONNX Runtime Web e o modelo facial
python3 tools/build_app.py --ai     # também baixa e comprime os modelos do modo pesquisa (requer: pip install onnx onnxruntime)
python3 -m http.server -d app 8000  # abra http://localhost:8000
```

A página precisa ser servida por HTTP (não abre por `file://`). A versão publicada como artifact do Claude usa exatamente os arquivos gerados em `app/`.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `app/index.html` | o app inteiro (HTML, CSS e JavaScript) |
| `tools/build_app.py` | baixa dependências e modelos e gera os arquivos que a página carrega |
| `tools/quantize_weights.py` | comprime pesos ONNX para int8 por canal |
| `docs/ROADMAP.md` | sprints até o app ficar pronto para pesquisa |
| `docs/METODOS.md` | métodos, parâmetros e referências |
| `supabase/migrations/` | banco do estudo no Supabase (tabelas `mdp_`): profissionais, participantes, identificação isolada, TCLE, anamnese, procedimentos, sessões, auditoria e RLS |
| `docs/ANAMNESE.md` | ficha do participante e anamnese: escalas, campos, permissões e referências |
| `docs/PROTOCOLO_CAPTURA.md` | como fotografar para pesquisa |
| `tools/validacao.py` | análise de validação a partir do backup (ICC, Bland-Altman, MDC95, concordância, kappa) |
| `docs/PROTOCOLO_VALIDACAO.md` | protocolo do estudo de validação e cálculo amostral |
| `docs/TCLE_modelo.md` | modelo de TCLE para fotos do rosto (adaptar e submeter ao CEP) |
| `vercel.json` | publicação na Vercel (monta o app durante o deploy) |
| `docs/LICENCAS.md` | licenças do código, dos modelos e das bases de dados |

## Aviso

Ferramenta educacional e de pesquisa, não faz diagnóstico. Os modelos do modo pesquisa foram treinados em bases de **uso não comercial** (ver `docs/LICENCAS.md`). Foto de rosto é dado biométrico pela LGPD: use somente com consentimento.
