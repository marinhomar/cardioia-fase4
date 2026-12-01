# CardioIA — Fase 4: Assistente Cardiológico com Visão Computacional

**Relatório técnico** · Marlon Paulino Marinho · RM566793 · 2TIAOR

## 1. Problema e dados

O objetivo é classificar radiografias de tórax em **normal** ou **pneumonia**, como apoio à triagem: é o exame de imagem mais pedido e mostra coração e pulmões na mesma imagem.

- **Dataset:** radiografias pediátricas de Kermany et al. (2018), na versão **PneumoniaMNIST 224×224** do MedMNIST v3 (licença CC BY 4.0). O arquivo é baixado no próprio notebook e conferido pela assinatura MD5.
- **Divisão oficial**, mantida sem mudanças (o teste foi usado uma única vez, no fim):

| Conjunto | Normal | Pneumonia | Total |
|---|---|---|---|
| Treino | 1.214 | 3.494 | 4.708 |
| Validação | 135 | 389 | 524 |
| Teste | 234 | 390 | 624 |

- Há quase **3 pneumonias para cada normal**. Um modelo que respondesse "pneumonia" para tudo teria 62,5% de acurácia no teste sem aprender nada. Por isso uso **pesos de classe** no treino e reporto **precisão e recall por classe**.

## 2. Pré-processamento

| Etapa | O que foi feito | Por quê |
|---|---|---|
| Checagem de vazamento | busca de imagens idênticas por hash MD5 entre os conjuntos | treino × teste: **0**; validação × teste: **0**; treino × validação: **8** (não afetam o teste) |
| Redimensionamento | 224×224 para a ResNet50; 128×128 para a CNN do zero | 224 é o tamanho nativo da ResNet; 128 reduz o custo da CNN |
| Conversão | `uint8` → `float32`; cinza → 3 canais iguais para a ResNet | a ResNet espera imagens RGB |
| Normalização | CNN: pixel ÷ 255; ResNet: `preprocess_input` da própria ResNet | cada rede recebe os valores na escala em que foi construída |
| Data augmentation (só treino) | rotação ±10°, zoom 10%, deslocamento 5%, contraste 10%; **sem espelhamento** | simula posicionamento do paciente; espelhar trocaria o lado do coração |
| Pesos de classe | normal 1,94; pneumonia 0,67 | compensa o desequilíbrio |

## 3. Modelos

- **CNN do zero:** três blocos de convolução + pooling (32, 64 e 128 filtros), batch normalization, dropout e saída sigmoide.
- **ResNet50 (ImageNet), em duas etapas:**
  1. **Congelada** (feature extraction): só a nova cabeça treina (524.801 parâmetros).
  2. **Fine-tuning:** libero o estágio `conv5`, com taxa de aprendizado 1e-5 e as camadas de batch normalization congeladas.
- Em todos: early stopping pela perda na validação e redução da taxa de aprendizado em platô. GPU L4 no Colab; TensorFlow 2.21 / Keras 3.13.

## 4. Resultados no conjunto de teste (624 imagens, limiar 0,5)

| Modelo | Acurácia | Precisão pneumonia | Recall pneumonia | F1 pneumonia | Recall normal | F1 normal | AUC | Treino (min) | Tamanho (MB) | ms por imagem |
|---|---|---|---|---|---|---|---|---|---|---|
| CNN do zero | 0,917 | 0,906 | 0,967 | 0,935 | 0,833 | 0,882 | 0,961 | 1,1 | 1,4 | 2,3 |
| ResNet50 congelada | 0,926 | 0,939 | 0,944 | 0,941 | 0,897 | 0,901 | 0,977 | 2,6 | 101,3 | 3,4 |
| **ResNet50 + fine-tuning** | **0,944** | **0,952** | **0,959** | **0,955** | **0,919** | **0,925** | **0,983** | 4,9 | 221,0 | 3,5 |

Tempos numa GPU L4 do Colab; o da ResNet com fine-tuning inclui a etapa congelada.

O que os números dizem:

1. **Transfer learning ganhou em todas as métricas de conjunto.** A AUC sobe de 0,961 (CNN do zero) para 0,977 (ResNet congelada) e 0,983 (com fine-tuning). O fine-tuning acrescentou 1,8 ponto de acurácia e 2,2 pontos de recall na classe normal sobre a ResNet congelada: liberar o estágio `conv5` deixou a rede se adaptar ao raio-X.
2. **A CNN do zero é uma boa linha de base**: é mais de 150 vezes menor que o modelo final (1,4 MB contra 221 MB) e mais rápida por imagem (2,3 ms contra 3,5 ms na GPU), com AUC de 0,961. Ela tem o maior recall de pneumonia a 0,5 (0,967), mas à custa de mais alarmes falsos (recall normal 0,833). Em um equipamento sem GPU, seria uma opção.
3. **O erro que mais importa** é o falso negativo (paciente com pneumonia liberado como normal). Por isso escolhi o limiar **na validação**, exigindo recall de pneumonia de pelo menos 95%. O limiar escolhido foi **0,432**. No teste, o modelo final ficou com **recall de pneumonia 0,967, precisão 0,943 e acurácia 0,942** (recall normal 0,902).

Figuras no repositório: distribuição das classes, exemplos, pré-processamento, curvas de treino, matrizes de confusão, curva ROC e Grad-CAM.

## 5. Onde a rede olha (Grad-CAM) e limites

O Grad-CAM, aplicado na camada `conv5_block3_out`, mostra que, nos acertos, o mapa fica quase sempre dentro do tórax (campos pulmonares e região do coração); num acerto de pneumonia, o ponto mais quente ficou na traqueia, acima dos pulmões. Nos erros, encontrei um caso que preocupa: uma radiografia **normal, menor e cercada por moldura preta larga**, recebeu "pneumonia" com probabilidade 0,97, e o mapa de calor ficou concentrado **na borda inferior da imagem**, abaixo do pulmão. A rede pode estar usando atalhos (moldura, enquadramento) em vez de sinais clínicos; ver relatório de ética.

**Teste com radiografias de fora do dataset.** Com 20 radiografias de **adultos** de outros hospitais (COVID-19 Image Data Collection; 10 normais, 10 com pneumonia bacteriana), o modelo final acertou **12 de 20 (60%)**: 8 das 10 pneumonias e só 4 das 10 normais. Ele chama de pneumonia a radiografia normal de adulto, sobretudo de idosos. Detalhes no relatório de ética; resultado imagem a imagem em `externo/resultado_externo.csv`.

**Protótipo:** aplicação **Flask** (`app/`) e célula interativa no Colab: a pessoa envia uma radiografia e recebe classe, probabilidade, limiar e mapa Grad-CAM, com o aviso de que é **apoio à decisão**.
