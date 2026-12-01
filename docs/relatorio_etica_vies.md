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
3. **Mudança de população (teste externo).** Com 20 radiografias de **adultos** de outros hospitais (COVID-19 Image Data Collection; 10 normais e 10 com pneumonia bacteriana), o modelo acertou 8 das 10 pneumonias e só **4 das 10 normais**: a acurácia cai de 94% para **60%**. Das 5 normais de pessoas com 54 anos ou mais, acertou 1. Em adultos, e sobretudo em idosos, ele chama radiografia normal de pneumonia; uma explicação provável é que o tórax adulto (mais calcificação, coração maior, outro enquadramento) não se parece com nada do treino infantil. As duas normais com probabilidade 1,00 foram feitas na projeção AP (uma com o paciente deitado), diferente da PA das outras. Entre mulheres (6 de 10) e homens (5 de 9), a diferença é de uma imagem e não permite conclusão. Com 20 imagens, é um sinal, não uma medida; mas basta para dizer que **o uso em adultos não é seguro** sem novo treino e nova validação.

## 4. Riscos e o que fazer com cada um

| Risco | Exemplo | Mitigação proposta |
|---|---|---|
| Uso fora da população de treino | aplicar em adultos ou idosos | bloquear essas faixas até validar; mostrar a faixa validada na tela |
| Atalho visual | moldura ou marcação decidindo o resultado | recortar bordas no pré-processamento; auditar o Grad-CAM de uma amostra a cada versão |
| Falso negativo | criança doente liberada | limiar para recall ≥ 95%; todo "normal" continua indo para laudo médico |
| Confiança excessiva | médico aceitar sem olhar | aviso fixo, probabilidade e mapa na tela; decisão final sempre humana |
| Deriva dos dados | troca de aparelho no hospital | monitorar a distribuição das probabilidades e o desempenho mensal (MLOps, Cap 7) |
| Privacidade | nome do paciente gravado na imagem | não guardar imagens no protótipo; anonimizar antes de qualquer treino |

## 5. Pontos legais (a validar com profissional) e próximos passos

Não sou advogado nem especialista regulatório. **LGPD:** radiografia é dado de saúde, portanto dado pessoal sensível (art. 5º, II e art. 11); uso real exigiria base legal, anonimização e registro do tratamento. **ANVISA:** software que apoia diagnóstico pode ser enquadrado como dispositivo médico (RDC nº 657/2022), com avaliação regulatória antes do uso clínico. A decisão clínica continua sendo do profissional de saúde.

Para reduzir o viés: treinar e validar também com o **NIH ChestX-ray14**, que traz idade e sexo, medindo recall e precisão por grupo; recortar bordas e textos antes da rede; validar com radiografias de hospitais brasileiros, com aprovação ética; e publicar um **model card** a cada versão.
