"""
Teste com radiografias de FORA do dataset de treino (validação com dado real).

As 20 imagens vêm do covid-chestxray-dataset (Cohen et al., GitHub ieee8023),
de pacientes ADULTOS, de vários hospitais e países: 10 sem achados ("No Finding")
e 10 com pneumonia bacteriana. O modelo foi treinado com radiografias de
CRIANÇAS de 1 a 5 anos de um único hospital, então este teste mede o quanto
ele aguenta uma mudança de população.

As imagens não vão para o repositório (licenças CC BY-NC-SA / NC-ND);
o arquivo externo_metadados.csv guarda o link, a licença e o DOI de cada uma.

Uso (com a pasta app/modelos preenchida):
    python externo/avaliar_externo.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

import keras

AQUI = Path(__file__).resolve().parent
MODELOS = AQUI.parent / "app" / "modelos"

modelo = keras.models.load_model(MODELOS / "resnet50_finetuning.keras", compile=False)
LIMIAR = json.loads((MODELOS / "limiar.json").read_text(encoding="utf-8"))["limiar"]


def preparar(caminho):
    """Mesmo pré-processamento do notebook e do app: cinza, 224x224, 3 canais, preprocess_input da ResNet."""
    img = np.array(Image.open(caminho).convert("L").resize((224, 224)), dtype="float32")
    x = np.repeat(img[..., None], 3, axis=-1)
    return keras.applications.resnet50.preprocess_input(x)


meta = pd.read_csv(AQUI / "externo_metadados.csv")
probs = []
for arq in meta["arquivo"]:
    x = preparar(AQUI / "imagens" / arq)
    probs.append(float(modelo.predict(x[None], verbose=0)[0, 0]))
meta["prob_pneumonia"] = np.round(probs, 3)
meta["previsto"] = np.where(meta["prob_pneumonia"] >= LIMIAR, "pneumonia", "normal")
meta["acertou"] = meta["previsto"] == meta["classe"]

print(meta[["arquivo", "classe", "sex", "age", "view", "prob_pneumonia", "previsto", "acertou"]].to_string(index=False))
for c in ["normal", "pneumonia"]:
    sub = meta[meta["classe"] == c]
    print(f"\n{c}: {sub['acertou'].sum()} de {len(sub)} corretas")
print(f"\nAcurácia externa: {meta['acertou'].mean():.2f} (limiar {LIMIAR})")
meta.drop(columns=["url"]).to_csv(AQUI / "resultado_externo.csv", index=False)
