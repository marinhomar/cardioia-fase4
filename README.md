# CardioIA · Fase 4: Assistente Cardiológico com Visão Computacional

FIAP, Inteligência Artificial, 2º ano (turma 2TIAOR)  
Marlon Paulino Marinho, RM566793 · Grupo 43 (faço o projeto sozinho)

Nesta fase, o CardioIA passou a "enxergar". Treinei redes neurais para olhar uma radiografia de tórax e dizer se ela parece **normal** ou com **pneumonia**, comparei uma rede feita do zero com uma rede pré-treinada (ResNet50) e coloquei a melhor numa página web em que a pessoa envia a imagem e vê o resultado junto com um mapa de calor mostrando onde a rede olhou.

## Links rápidos

| O quê | Onde |
|---|---|
| Notebook no Colab | https://colab.research.google.com/drive/17RriGdTPHll4GotP-g3BZFK_YgDFxCON |
| Notebook no repositório | [notebooks/CardioIA_Fase4_visao_computacional.ipynb](notebooks/CardioIA_Fase4_visao_computacional.ipynb) |
| Relatório técnico (pré-processamento e resultados) | [docs/relatorio_tecnico.pdf](docs/relatorio_tecnico.pdf) |
| Relatório de ética e viés (Ir Além 1) | [docs/relatorio_etica_vies.pdf](docs/relatorio_etica_vies.pdf) |
| Protótipo Flask | [app/](app/) |
| Modelo treinado (221 MB) | [Release v1.0](https://github.com/marinhomar/cardioia-fase4/releases/tag/v1.0) |

## O problema

A radiografia de tórax é o exame de imagem mais pedido na triagem e mostra coração e pulmões na mesma imagem. Numa fila longa, um sistema que separe as imagens com mais chance de alteração ajuda a equipe a laudar primeiro quem mais precisa. O modelo **não dá diagnóstico**: ele faz uma segunda leitura e mostra em que região se baseou.

## Os dados

Usei as radiografias pediátricas de Kermany et al. (2018), na versão **PneumoniaMNIST 224×224** do MedMNIST v3 (licença CC BY 4.0). O notebook baixa o arquivo e confere a assinatura MD5 antes de usar.

| Conjunto | Normal | Pneumonia | Total |
|---|---|---|---|
| Treino | 1.214 | 3.494 | 4.708 |
| Validação | 135 | 389 | 524 |
| Teste | 234 | 390 | 624 |

![Quantidade de imagens por classe em cada conjunto](docs/img/01_distribuicao.png)

Há quase 3 pneumonias para cada normal. Um modelo que dissesse "pneumonia" para tudo acertaria 62,5% do teste sem aprender nada, por isso a acurácia sozinha não basta.

## O que tem em cada pasta

| Pasta | Conteúdo |
|---|---|
| `notebooks/` | O notebook completo, executado no Colab com GPU L4 |
| `app/` | Protótipo Flask: `app.py`, a página (`templates/`), `requirements.txt` e o atalho `iniciar_cardioia.bat` |
| `app/modelos/` | `limiar.json` (o modelo `resnet50_finetuning.keras` fica na Release, porque passa de 100 MB) |
| `externo/` | Teste com 20 radiografias de fora do dataset: script, metadados com link e licença de cada imagem, e o resultado (as imagens não vão para o repositório) |
| `docs/` | Relatórios em PDF (e o texto em Markdown), as figuras geradas pelo notebook (`img/`) e as métricas em CSV |
| `prints/` | Telas do protótipo funcionando |

## Como testar

### Notebook

Abra o link do Colab, escolha *Ambiente de execução > Alterar o tipo de ambiente > GPU* (T4 ou L4) e clique em *Executar tudo*. Numa L4, os treinos somam cerca de 6 minutos; numa T4, leva bem mais. No fim, ele baixa um `.zip` com métricas e figuras e o modelo final, e o último bloco pede uma radiografia para testar ali mesmo.

### Protótipo Flask

Precisa de Python 3.10 a 3.12.

1. Baixe `resnet50_finetuning.keras` da Release e coloque em `app/modelos/` (o `limiar.json` já está lá).
2. No Windows, dê dois cliques em `app/iniciar_cardioia.bat`. Ele cria o ambiente, instala as dependências e abre o navegador. Em outro sistema:

```bash
cd app
pip install -r requirements.txt
python app.py
```

3. Abra `http://127.0.0.1:5000`, envie uma radiografia (PNG ou JPG, até 10 MB) e veja a classe, a probabilidade, o limiar e o mapa de calor.

## Como o trabalho foi feito

1. **Pré-processamento:** procurei imagens repetidas entre os conjuntos (nenhuma entre treino e teste), redimensionei (224×224 para a ResNet, 128×128 para a CNN), converti para `float32` e para 3 canais na ResNet, normalizei na escala de cada rede e usei data augmentation leve só no treino (rotação, zoom, deslocamento e contraste). **Não espelhei as imagens**, porque o coração fica do lado esquerdo e uma radiografia espelhada não existe na vida real. Também usei **pesos de classe** para compensar o desequilíbrio.
2. **CNN do zero:** três blocos de convolução e pooling (32, 64 e 128 filtros), batch normalization e dropout.
3. **Transfer learning com ResNet50:** primeiro congelada, treinando só a camada final; depois liberei o último estágio (`conv5`) com taxa de aprendizado bem baixa (1e-5), mantendo as camadas de batch normalization congeladas.
4. **Avaliação:** o teste foi usado uma única vez, no fim. Todas as escolhas olharam só a validação.

![A mesma radiografia original, pré-processada e com quatro variações de data augmentation](docs/img/04_preprocessamento.png)

## Resultados (teste, 624 imagens)

Limiar 0,5:

| Modelo | Acurácia | Precisão pneumonia | Recall pneumonia | F1 pneumonia | Recall normal | AUC | Tamanho | Treino |
|---|---|---|---|---|---|---|---|---|
| CNN do zero | 0,917 | 0,906 | 0,967 | 0,935 | 0,833 | 0,961 | 1,4 MB | 1,1 min |
| ResNet50 congelada | 0,926 | 0,939 | 0,944 | 0,941 | 0,897 | 0,977 | 101 MB | 2,6 min |
| **ResNet50 + fine-tuning** | **0,944** | **0,952** | **0,959** | **0,955** | **0,919** | **0,983** | 221 MB | 4,9 min |

Print da saída do notebook no Colab (relatório por classe e tabela comparativa):

![Métricas no teste, saída do notebook no Colab](prints/metricas_colab.png)

![Matrizes de confusão dos três modelos no teste](docs/img/07_matrizes_confusao.png)

![Curvas ROC dos três modelos no teste](docs/img/08_roc.png)

- **Transfer learning ganhou.** A AUC sobe de 0,961 (CNN do zero) para 0,977 (ResNet congelada) e 0,983 (com fine-tuning). O fine-tuning ainda acrescentou 1,8 ponto de acurácia e 2,2 pontos de recall na classe normal.
- **O erro que mais importa é deixar passar uma pneumonia.** Por isso escolhi o limiar de decisão na validação, exigindo recall de pneumonia de pelo menos 95%. O limiar ficou em **0,432**, e no teste o modelo final chegou a **recall de pneumonia 0,967** (precisão 0,943, acurácia 0,942).
- **A CNN do zero é uma boa linha de base:** mais de 150 vezes menor, com AUC de 0,961. Ela acha quase tantas pneumonias quanto o modelo final, mas dá mais alarmes falsos (recall normal 0,833).

## Onde a rede olhou (Grad-CAM)

![Radiografias do teste com o mapa de calor do Grad-CAM: acertos e erros do modelo final](docs/img/09_gradcam.png)

Nos acertos, o mapa fica quase sempre dentro do tórax; num deles, o ponto mais quente está na traqueia, acima dos pulmões. Num dos erros, uma radiografia normal menor, cercada por uma moldura preta larga, recebeu "pneumonia" com probabilidade 0,97, e o mapa ficou na borda de baixo da imagem, abaixo dos pulmões. É um sinal de que a rede pode usar atalhos visuais (enquadramento, moldura), e isso está discutido no relatório de ética.

## Teste com radiografias de fora do dataset

As 20 radiografias vêm do COVID-19 Image Data Collection (Cohen et al., 2020): **adultos de 25 a 78 anos**, de vários hospitais e países, 10 sem achados e 10 com pneumonia bacteriana. O modelo foi treinado só com crianças de 1 a 5 anos de um hospital. O limiar é o mesmo do teste oficial (0,432).

| | Acertos | Taxa |
|---|---|---|
| Pneumonia (10) | 8 | recall 80% |
| Normal (10) | 4 | 40% |
| **Total (20)** | **12** | **60%** |
| Mulheres (10) | 6 | 60% |
| Homens (9; uma imagem sem sexo informado) | 5 | 56% |

- O modelo **puxa para pneumonia** em adultos: 6 das 10 radiografias normais foram classificadas como pneumonia, 5 delas com probabilidade acima de 0,85.
- Os erros nas normais se concentram nas pessoas mais velhas: das 5 normais com idade de 54 anos ou mais, 4 viraram "pneumonia" (54, 70, 75 e 78 anos). As duas sem idade informada também. Acertou as de 27, 39, 43 e 61 anos.
- As duas pneumonias perdidas são de adultos jovens (28 e 30 anos), com probabilidade 0,08 e 0,32.
- Com 20 imagens, cada erro vale 5 pontos. O resultado é um **sinal**, não uma medida precisa. Mas a queda de 94% para 60% mostra que o modelo **não pode ser usado em adultos** sem novo treino e nova validação.

Métricas de fairness por sexo e por idade (taxa de positivos, TPR e FPR por grupo): `externo/fairness.py`. Por sexo, o recall é igual (0,80 e 0,80); por idade, o alarme falso em pessoas saudáveis vai de 0% (menos de 50 anos) a 80% (50 anos ou mais). Detalhes no relatório de ética.

Resultado imagem a imagem: `externo/resultado_externo.csv`. Metadados, link e licença de cada imagem: `externo/externo_metadados.csv` (as imagens não vão para o repositório, por causa das licenças CC BY-NC).

## O protótipo

A página Flask recebe a radiografia, mostra a classe, a probabilidade, o limiar e o mapa de calor. Abaixo, duas radiografias de adultos do teste externo:

| Pneumonia (probabilidade 100%) | Normal (probabilidade 1%) |
|---|---|
| ![Protótipo Flask com radiografia de pneumonia](prints/flask_resultado_pneumonia.png) | ![Protótipo Flask com radiografia normal](prints/flask_resultado_normal.png) |

Na radiografia com pneumonia, o mapa acende no pulmão direito, onde está a opacidade, mas também no canto superior direito, onde há marcações do aparelho. É o mesmo tipo de atalho visto no Grad-CAM do teste.

A mesma análise roda dentro do Colab, na última célula do notebook ([print](prints/prototipo_colab.png)).

As duas radiografias dos prints vêm de casos do Eurorad (casos 6312 e 16745), via COVID-19 Image Data Collection, licença CC BY-NC-SA 4.0.


## Limites

- As radiografias de treino são só de **crianças de 1 a 5 anos, de um único hospital**. O desempenho em adultos não é garantido.
- O modelo classifica só **normal × pneumonia**. Não reconhece outras doenças.
- É uma ferramenta de **apoio à decisão**: o resultado precisa ser confirmado por um médico.
- O protótipo não guarda as imagens enviadas.

## Referências

- Kermany, D. S. et al. Identifying Medical Diagnoses and Treatable Diseases by Image-Based Deep Learning. *Cell*, 2018.
- Yang, J. et al. MedMNIST v2: A large-scale lightweight benchmark for 2D and 3D biomedical image classification. *Scientific Data*, 2023.
- He, K. et al. Deep Residual Learning for Image Recognition. *CVPR*, 2016.
- Selvaraju, R. R. et al. Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization. *ICCV*, 2017.
- Cohen, J. P. et al. COVID-19 Image Data Collection. arXiv:2006.11988, 2020 (imagens do teste externo).
