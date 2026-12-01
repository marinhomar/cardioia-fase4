"""
Métricas de fairness no teste externo (Ir Além 1).

O dataset de treino (PneumoniaMNIST) não informa sexo nem idade, então a
equidade só pode ser medida no teste externo, que traz esses dados.

Grupos: sexo (F, M) e faixa de idade (< 50 anos, >= 50 anos).
Métricas por grupo:
  taxa de positivos   P(previsto = pneumonia)          -> paridade demográfica
  TPR (recall)        P(previsto = pneumonia | doente)  -> igualdade de oportunidade
  FPR                 P(previsto = pneumonia | normal)  -> com a TPR, odds equalizadas
Diferença = maior valor - menor valor entre os grupos (0 = igual).

Uso:
    python externo/fairness.py
"""
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
df = pd.read_csv(AQUI / "resultado_externo.csv")
df["doente"] = (df["classe"] == "pneumonia").astype(int)
df["positivo"] = (df["previsto"] == "pneumonia").astype(int)
df["faixa_idade"] = pd.cut(df["idade"], bins=[0, 49.9, 200], labels=["< 50 anos", ">= 50 anos"])


def metricas(g):
    doentes, normais = g[g["doente"] == 1], g[g["doente"] == 0]
    return pd.Series({
        "n": len(g),
        "doentes": len(doentes),
        "normais": len(normais),
        "taxa_positivos": g["positivo"].mean(),
        "TPR (recall)": doentes["positivo"].mean() if len(doentes) else float("nan"),
        "FPR": normais["positivo"].mean() if len(normais) else float("nan"),
        "acuracia": (g["positivo"] == g["doente"]).mean(),
    })


linhas = []
for atributo in ["sexo", "faixa_idade"]:
    sub = df.dropna(subset=[atributo])
    tabela = sub.groupby(atributo, observed=True).apply(metricas, include_groups=False)
    print(f"\n=== {atributo} (sem informação: {df[atributo].isna().sum()} imagem(ns)) ===")
    print(tabela.round(2).to_string())
    for m in ["taxa_positivos", "TPR (recall)", "FPR"]:
        dif = tabela[m].max() - tabela[m].min()
        linhas.append({"atributo": atributo, "metrica": m, "diferenca": round(dif, 2)})
        print(f"diferença de {m}: {dif:.2f}")
    tabela.round(3).to_csv(AQUI / f"fairness_{atributo}.csv")

pd.DataFrame(linhas).to_csv(AQUI / "fairness_diferencas.csv", index=False)
print("\nAtenção: 20 imagens no total; alguns grupos têm só 2 a 8 imagens por classe. Os números indicam direção, não precisão.")
