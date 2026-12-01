# CardioIA — Fase 4: Relatório de ética e viés (Ir Além 1)

Marlon Paulino Marinho · RM566793 · 2TIAOR

## 1. Para que o modelo serve, e para que não serve

O modelo indica se uma radiografia de tórax **parece normal ou parece ter pneumonia**, mostrando onde olhou (Grad-CAM). Ele serve como **segunda leitura na triagem**, para priorizar a fila de laudos. Ele **não** dá diagnóstico, **não** substitui o médico e **não** foi validado para uso clínico. Toda tela do protótipo traz esse aviso.

## 2. Quem está, e quem não está, nos dados

| Característica | Situação no dataset | Consequência |
|---|---|---|
| Idade | só **crianças de 1 a 5 anos** (Guangzhou Women and Children's Medical Center, China) | o desempenho em adultos e idosos **não é conhecido** a partir do teste oficial |
| Local e equipamento | **um único hospital** | outro aparelho, outro protocolo de exposição ou outra população podem derrubar o desempenho |
| Sexo, idade exata, etnia | **não informados** por imagem | é impossível medir equidade por grupo dentro do dataset (métricas de fairness do Cap 7) |
| Classes | ~3 pneumonias para cada normal | risco de o modelo "puxar" para pneumonia; tratado com pesos de classe e métricas por classe |
| Rótulos | definidos por especialistas a partir dos laudos | podem conter erros de rotulagem, que o modelo aprende junto |

**O que isso quer dizer:** os 94,4% de acurácia valem para crianças pequenas, naquele hospital, naquele tipo de aparelho. Fora disso, é preciso medir de novo.

## 3. O que eu medi

1. **Desempenho por classe** (teste oficial, modelo final, limiar 0,432): recall de pneumonia **0,967** e recall de normal **0,902**. O modelo erra mais em quem é saudável (alarmes falsos) do que em quem está doente, por escolha: o limiar foi ajustado na validação para priorizar o recall da pneumonia.
2. **Atalhos visuais (Grad-CAM):** num erro, uma radiografia normal, menor e cercada por **moldura preta larga**, recebeu "pneumonia" com probabilidade 0,97 e o mapa de calor ficou **na borda inferior da imagem**, abaixo do pulmão. No protótipo, com uma radiografia de adulto, o mapa também acendeu no canto superior direito, onde há marcações do aparelho. O modelo pode estar associando moldura e enquadramento à doença. Esse é o mesmo tipo de falha descrito na literatura com marcações de hospital e de aparelho portátil.
3. **Mudança de população (teste externo).** Medi o que acontece quando a população muda, com 20 radiografias de **adultos** de outros hospitais (COVID-19 Image Data Collection), 10 normais e 10 com pneumonia bacteriana:

| Grupo | Acertos |
|---|---|
| Pneumonia | 8 de 10 |
| Normal | **4 de 10** |
| Mulheres | 6 de 10 (60%) |
| Homens | 5 de 9 (56%) |
| Normais com 54 anos ou mais | **1 de 5** |

   A acurácia cai de 94% no teste oficial para **60%**. O padrão do erro é claro: em adultos, e sobretudo em idosos, o modelo chama radiografia normal de pneumonia. Uma explicação provável é que o tórax adulto e idoso (mais calcificação, coração maior, outro enquadramento) não se parece com nada do treino infantil. As duas normais que receberam probabilidade 1,00 foram feitas na projeção AP (o raio entra pela frente do tórax; uma delas com o paciente deitado), diferente da projeção PA das outras oito. A diferença entre mulheres e homens (60% × 56%) é de uma imagem e não permite conclusão. Com 20 imagens, isso é um sinal, não uma medida; mas é o bastante para dizer que **o uso em adultos não é seguro** sem novo treino e nova validação.

## 4. Riscos e o que fazer com cada um

| Risco | Exemplo | Mitigação proposta |
|---|---|---|
| Uso fora da população de treino | aplicar em adultos ou idosos | bloquear o uso para essas faixas até validar; mostrar a faixa validada na tela |
| Atalho visual | moldura, texto ou marcação decidindo o resultado | recortar bordas no pré-processamento; auditar Grad-CAM de uma amostra a cada versão |
| Falso negativo | criança doente liberada | limiar escolhido para recall ≥ 95%; todo "normal" continua indo para laudo médico |
| Falso positivo | criança saudável encaminhada | aceito como custo menor; acompanhar a taxa de alarmes falsos |
| Confiança excessiva do usuário | médico aceitar sem olhar | aviso fixo, exibição da probabilidade e do mapa; decisão final sempre humana |
| Deriva dos dados | troca de aparelho no hospital | monitorar a distribuição das probabilidades e o desempenho mensal (MLOps, Cap 7) |
| Privacidade | radiografia com nome do paciente na imagem | não guardar imagens no protótipo; anonimizar antes de qualquer treino |

## 5. Pontos legais e regulatórios (a validar com profissional)

Não sou advogado nem especialista regulatório; os pontos abaixo precisam ser confirmados com quem é.

- **LGPD:** radiografia é **dado de saúde**, portanto **dado pessoal sensível** (art. 5º, II), com regras próprias de tratamento (art. 11). Um uso real exigiria base legal, anonimização e registro do tratamento.
- **ANVISA:** um software que apoia diagnóstico pode ser enquadrado como **software como dispositivo médico** (RDC nº 657/2022), o que exige avaliação regulatória antes do uso clínico.
- **Responsabilidade:** a decisão clínica continua sendo do profissional de saúde.

## 6. Próximos passos para reduzir o viés

1. Treinar e validar também com o **NIH ChestX-ray14**, que traz idade e sexo, e medir recall e precisão por grupo.
2. Recortar automaticamente as bordas e textos da radiografia antes da rede.
3. Validar com radiografias de outros hospitais brasileiros, com aprovação ética.
4. Publicar um **model card** com população, limites e métricas por grupo a cada versão.
