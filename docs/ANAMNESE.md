# Ficha do participante e anamnese (formulário 1.0)

Preenchida pelo profissional no app pelo endereço da Vercel (botão **Acompanhamento → Ficha** ou **Novo participante**), com login. Os dados ficam no banco Supabase do estudo; as fotos continuam só no dispositivo.

## Estrutura

| Parte | Tabela | Quem vê |
|---|---|---|
| Identificação: nome, nome social, CPF (com dígito verificador), nascimento, sexo ao nascer, identidade de gênero, cor ou raça (IBGE), escolaridade, ocupação, contatos, CEP/cidade/UF, contato de emergência | `mdp_participantes_identificacao` | só o profissional responsável |
| Código, ano de nascimento e sexo (copiados automaticamente) | `mdp_participantes` | responsável; coordenador (leitura) |
| TCLE: versão, data, pesquisa, uso de imagem, contato futuro, revogação | `mdp_consentimentos` | responsável; coordenador (leitura) |
| Anamnese (abaixo) | `mdp_anamneses` | responsável; coordenador (leitura, pelo código) |
| Procedimentos prévios: tipo, data (exata ou aproximada), regiões, produto | `mdp_procedimentos` | responsável; coordenador (leitura) |
| Sessões: índices, contagens e métricas por zona (sem fotos) | `mdp_sessoes`, `mdp_metricas_zona` | responsável; coordenador (leitura) |

Toda escrita e toda leitura da identificação ficam registradas em `mdp_auditoria` (quem, quando, tabela, participante).

Administração: o coordenador principal (e-mail em `mdp_priv.mdp_admins`, fora da API) vira coordenador ao salvar o cadastro e não pode perder o papel. Coordenadores veem os profissionais, mudam papéis, mantêm a lista de convites (`mdp_convites`) e leem a auditoria; continuam sem acesso à identificação dos participantes. O e-mail do cadastro do profissional é sempre o da conta, não o digitado.

## Anamnese

1. **Fototipo** — questionário de Fitzpatrick (1988), 10 itens de 0 a 4 pontos: disposição genética (olhos, cabelo, pele não exposta, sardas), reação ao sol (queimadura, intensidade do bronzeado, bronzeado em horas, reação do rosto) e hábitos de bronzeamento (última exposição, exposição do rosto). Soma 0–40: 0–7 I · 8–16 II · 17–24 III · 25–30 IV · > 30 V–VI. O profissional confirma o fototipo (necessário para separar V de VI). O ITA° medido pelo app na foto complementa o questionário.
2. **Exposição solar e fotoproteção** — horas de sol por dia, trabalho ao ar livre, frequência de protetor e FPS, câmara de bronzeamento, queimaduras com bolhas na vida.
3. **Hábitos** — tabagismo (nunca, ex, atual) com **maços-ano** = cigarros por dia ÷ 20 × anos fumando (calculado no banco), anos sem fumar, doses de álcool por semana, sono e água.
4. **Saúde** — condições de pele, doenças sistêmicas, medicamentos (texto livre), isotretinoína oral nos últimos 12 meses, retinoide tópico, anticoncepcional hormonal, reposição hormonal, fotossensibilizantes, corticoide, alergias, queloide, câncer de pele, gestação, amamentação e fase reprodutiva.
5. **Cuidados com a pele** — rotina atual (sabonete, hidratante, protetor, retinoide, ácidos, vitamina C, maquiagem).
6. **Avaliação do profissional**
   - **Glogau** (1996), tipos 1–4: sem rugas, rugas em movimento, rugas em repouso, só rugas.
   - **Fitzpatrick–Goldman** de rugas e elastose (Fitzpatrick et al., 1996), escore 1–9; a classe (I 1–3, II 4–6, III 7–9) é calculada e o banco recusa classe e escore incoerentes.
   - **IGA de acne** (Investigator's Global Assessment, padrão FDA), 0 limpa a 4 grave.

O formulário inteiro também é guardado em `respostas` (JSON) com a versão, para que mudanças futuras não quebrem dados antigos.

## O que ficou de fora e por quê

- **DLQI, Skindex e FACE-Q**: questionários de qualidade de vida e satisfação com licença dos autores. Podem entrar depois, com a licença registrada.
- **MASI/mMASI** (melasma) e contagens de lesões: o app já mede manchas e acne na foto; a escala do avaliador pode ser acrescentada se o estudo focar melasma.

## Visões para análise

`mdp_v_pesquisa_anamnese` e `mdp_v_pesquisa_sessoes` juntam os dados pelo **código**, sem nome nem CPF, e respeitam as permissões de quem consulta. `mdp_v_pesquisa_sessoes` traz a data da última toxina botulínica antes de cada sessão, para controlar o efeito sobre as rugas (≈ 3–4 meses).

## Referências

- Fitzpatrick TB. The validity and practicality of sun-reactive skin types I through VI. *Arch Dermatol*. 1988;124(6):869–71.
- Sachdeva S. Fitzpatrick skin typing: applications in dermatology. *Indian J Dermatol Venereol Leprol*. 2009;75(1):93–6.
- Glogau RG. Aesthetic and anatomic analysis of the aging skin. *Semin Cutan Med Surg*. 1996;15(3):134–8.
- Fitzpatrick RE, Goldman MP, Satur NM, Tope WD. Pulsed carbon dioxide laser resurfacing of photo-aged facial skin. *Arch Dermatol*. 1996;132(4):395–402.
- U.S. FDA. Acne vulgaris: establishing effectiveness of drugs intended for treatment — guidance for industry (IGA de 5 pontos). 2018.
- IBGE. Classificação de cor ou raça (branca, preta, parda, amarela, indígena).
- Lei 13.709/2018 (LGPD), art. 11 e 13: dados pessoais sensíveis e pesquisa em saúde.
