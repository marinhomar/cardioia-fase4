# CardioIA — Fase 4: Relatório de ética e viés (Ir Além 1)

Marlon Paulino Marinho · RM566793 · 2TIAOR

## 1. Para que o modelo serve, e para que não serve

O modelo indica se uma radiografia de tórax **parece normal ou com pneumonia** e mostra onde olhou (Grad-CAM). Serve como **segunda leitura na triagem**. **Não** dá diagnóstico, **não** substitui o médico e **não** foi validado para uso clínico; a tela do protótipo traz esse aviso.

## 2. Quem está, e quem não está, nos dados

| Característica | Situação no dataset | Consequência |
|---|---|---|
| Idade | só **crianças de 1 a 5 anos** (Guangzhou Women and Children's Medical Center, China) | o desempenho em adultos e idosos **não é conhecido** a partir do teste oficial |
| Local e equipamento | **um único hospital** | outro aparelho, outro protocolo de exposição ou outra população podem derrubar o desempenho |
| Sexo, idade exata, etnia | **não informados** por imagem | é impossível medir equidade por grupo dentro do dataset (métricas de fairness do Cap 7) |
| Classes | ~3 pneumonias para cada normal | risco de o modelo "puxar" para pneumonia; tratado com pesos de classe e métricas por classe |

Os 94,4% de acurácia valem para crianças pequenas, naquele hospital e tipo de aparelho.

## 3. O que eu medi

1. **Desempenho por classe** (teste oficial, modelo final, limiar 0,432): recall de pneumonia **0,967** e recall de normal **0,902**. Ele erra mais com saudáveis do que com doentes, por escolha do limiar.
2. **Atalhos visuais (Grad-CAM):** num erro, uma radiografia normal, menor e cercada por **moldura preta larga**, recebeu "pneumonia" com probabilidade 0,97 e o mapa de calor ficou **na borda inferior da imagem**, abaixo do pulmão. No protótipo, com uma radiografia de adulto, o mapa também acendeu no canto com marcações do aparelho. O modelo pode estar associando moldura e enquadramento à doença.
3. **Mudança de população (teste externo).** Com 20 radiografias de **adultos** de outros hospitais (COVID-19 Image Data Collection; 10 normais e 10 com pneumonia bacteriana), o modelo acertou 8 das 10 pneumonias e só **4 das 10 normais**: a acurácia cai de 94% para **60%**. O tórax adulto não se parece com nada do treino infantil. As duas normais com probabilidade 1,00 foram feitas na projeção AP (uma com o paciente deitado), diferente da PA das outras.
4. **Métricas de fairness.** Como o dataset de treino não informa sexo nem idade, a equidade só pôde ser medida no teste externo (`externo/fairness.py`):

| Grupo | Taxa de positivos | TPR (recall) | FPR |
|---|---|---|---|
| Mulheres (10) | 0,70 | 0,80 | 0,60 |
| Homens (9) | 0,78 | 0,80 | 0,75 |
| Menos de 50 anos (11) | 0,55 | 0,75 | 0,00 |
| 50 anos ou mais (7) | 0,86 | 1,00 | **0,80** |

   Por **sexo**, a igualdade de oportunidade é atendida (diferença de TPR 0,00), a paridade demográfica fica perto (0,08) e a diferença de FPR (0,15) é de uma imagem. Por **idade**, as odds equalizadas falham: a diferença de FPR é **0,80**, porque 4 de 5 pessoas saudáveis com 50 anos ou mais receberam alarme falso, contra nenhuma abaixo de 50. Com grupos de 2 a 8 imagens por classe, é um sinal, não uma medida, mas basta para dizer que **o uso em adultos, sobretudo idosos, não é seguro** sem novo treino e nova validação.

## 4. Riscos e o que fazer com cada um

| Risco | Exemplo | Mitigação proposta |
|---|---|---|
| Uso fora da população de treino | aplicar em adultos ou idosos | bloquear essas faixas até validar |
| Atalho visual | moldura ou marcação decidindo o resultado | recortar bordas no pré-processamento; auditar o Grad-CAM de uma amostra a cada versão |
| Falso negativo | criança doente liberada | limiar para recall ≥ 95%; todo "normal" continua indo para laudo médico |
| Confiança excessiva | médico aceitar sem olhar | aviso fixo, probabilidade e mapa na tela; decisão final sempre humana |
| Privacidade | nome do paciente gravado na imagem | não guardar imagens no protótipo; anonimizar antes de qualquer treino |

## 5. Pontos legais (a validar com profissional) e próximos passos

**LGPD:** radiografia é dado de saúde, portanto dado pessoal sensível (art. 5º, II e art. 11); uso real exigiria base legal, anonimização e registro do tratamento. **ANVISA:** software que apoia diagnóstico pode ser enquadrado como dispositivo médico (RDC nº 657/2022), com avaliação regulatória antes do uso clínico.

Para reduzir o viés: treinar e validar com o **NIH ChestX-ray14** (traz idade e sexo), medindo as métricas por grupo; recortar bordas antes da rede; validar em hospitais brasileiros; publicar um **model card** a cada versão.
