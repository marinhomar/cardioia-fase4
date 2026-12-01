"""
CardioIA Fase 4: protótipo web do assistente de radiografia de tórax.

Envie uma radiografia (PNG ou JPG). O assistente devolve:
  - a classe (normal ou pneumonia) e a probabilidade de pneumonia;
  - um mapa de calor (Grad-CAM) mostrando as regiões que mais pesaram na decisão.

Modelo: ResNet50 com transfer learning e fine-tuning, treinada no notebook
notebooks/CardioIA_Fase4_visao_computacional.ipynb. O limiar de decisão foi
escolhido na validação para garantir recall de pelo menos 95% na pneumonia.

Uso:  python app.py   e abra http://127.0.0.1:5000
Protótipo acadêmico de apoio à decisão. Não faz diagnóstico.
"""
import base64
import io
import json
from pathlib import Path

import numpy as np
from flask import Flask, render_template, request
from PIL import Image, UnidentifiedImageError

import keras
import tensorflow as tf

PASTA = Path(__file__).parent
MODELO = PASTA / "modelos" / "resnet50_finetuning.keras"
LIMIAR = json.loads((PASTA / "modelos" / "limiar.json").read_text(encoding="utf-8"))["limiar"]
CAMADA_GRADCAM = "conv5_block3_out"
TAMANHO_MAXIMO = 10 * 1024 * 1024   # 10 MB

modelo = keras.models.load_model(MODELO)
grad_model = keras.Model(modelo.input, [modelo.get_layer(CAMADA_GRADCAM).output, modelo.output])

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = TAMANHO_MAXIMO


def preprocessar(img_cinza):
    """Mesmo pré-processamento do notebook: 224×224, 3 canais, escala da ResNet50."""
    x = tf.image.grayscale_to_rgb(tf.convert_to_tensor(img_cinza[..., None], tf.float32))
    return keras.applications.resnet50.preprocess_input(x).numpy()


def gradcam(x):
    with tf.GradientTape() as fita:
        mapas, saida = grad_model(x[None])
        alvo = saida[:, 0]
    grads = fita.gradient(alvo, mapas)
    pesos = tf.reduce_mean(grads, axis=(0, 1, 2))
    cam = tf.nn.relu(tf.reduce_sum(mapas[0] * pesos, axis=-1)).numpy()
    cam = cam / (cam.max() + 1e-8)
    return float(saida[0, 0]), tf.image.resize(cam[..., None], (224, 224)).numpy()[..., 0]


def sobrepor(img_cinza, cam):
    """Pinta o mapa de calor por cima da radiografia (azul = pouco peso, vermelho = muito)."""
    import matplotlib
    cores = matplotlib.colormaps["jet"](cam)[..., :3]
    base = np.repeat(img_cinza[..., None] / 255.0, 3, axis=-1)
    mistura = (0.6 * base + 0.4 * cores) * 255
    return Image.fromarray(mistura.astype(np.uint8))


def para_base64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


@app.route("/", methods=["GET", "POST"])
def inicio():
    if request.method == "GET":
        return render_template("index.html")
    arquivo = request.files.get("radiografia")
    if not arquivo or not arquivo.filename:
        return render_template("index.html", erro="Escolha uma imagem antes de enviar.")
    try:
        img = Image.open(arquivo.stream).convert("L").resize((224, 224))
    except (UnidentifiedImageError, OSError):
        return render_template("index.html", erro="O arquivo enviado não é uma imagem PNG ou JPG válida.")
    img_cinza = np.array(img)
    prob, cam = gradcam(preprocessar(img_cinza))
    classe = "pneumonia" if prob >= LIMIAR else "normal"
    return render_template("index.html", resultado={
        "classe": classe, "prob": prob, "limiar": LIMIAR, "nome": arquivo.filename,
        "original": para_base64(img), "mapa": para_base64(sobrepor(img_cinza, cam))})


@app.errorhandler(413)
def grande_demais(_):
    return render_template("index.html", erro="Imagem acima de 10 MB."), 413


if __name__ == "__main__":
    app.run(debug=False)
