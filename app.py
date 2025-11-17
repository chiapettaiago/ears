import os
import mimetypes
import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify

load_dotenv()

app = Flask(__name__)

# Config
HF_TOKEN = os.environ.get("HF_TOKEN")
HF_MODEL = os.environ.get("HF_MODEL", "openai/whisper-large-v3-turbo")
HF_API_URL = os.environ.get("HF_API_URL", "https://router.huggingface.co/hf-inference/models")

ALLOWED_EXTENSIONS = {"wav", "mp3", "m4a", "flac", "ogg", "webm"}


def allowed_file(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def guess_content_type(filename):
    ctype, _ = mimetypes.guess_type(filename)
    if ctype:
        return ctype
    # fallback to common audio types by extension
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
    if ext == "mp3":
        return "audio/mpeg"
    if ext == "m4a":
        return "audio/mp4"
    if ext == "flac":
        return "audio/flac"
    if ext == "wav":
        return "audio/wav"
    if ext == "ogg":
        return "audio/ogg"
    if ext == "webm":
        return "audio/webm"
    return "application/octet-stream"


@app.route("/")
def index():
    return render_template("index.html")


def build_hf_url(model_name: str) -> str:
    """Return the target HF inference URL for the given model."""
    base = HF_API_URL.rstrip("/")
    if "{model}" in base:
        return base.replace("{model}", model_name)
    return f"{base}/{model_name}"


@app.route("/transcribe", methods=["POST"])
def transcribe():
    if HF_TOKEN is None:
        return jsonify({"error": "HF_TOKEN não definido. Exporte HF_TOKEN no ambiente."}), 400

    if "file" not in request.files:
        return jsonify({"error": "Arquivo de áudio não enviado (campo 'file')."}), 400

    f = request.files["file"]
    if f.filename == "":
        return jsonify({"error": "Nome do arquivo vazio."}), 400

    if not allowed_file(f.filename):
        return jsonify({"error": f"Extensão não permitida. Permitidas: {', '.join(sorted(ALLOWED_EXTENSIONS))}"}), 400

    audio_bytes = f.read()

    if HF_TOKEN is None:
        return jsonify({"error": "Defina a variável HF_TOKEN antes de transcrever."}), 400

    url = build_hf_url(HF_MODEL)
    content_type = guess_content_type(f.filename)
    headers = {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Accept": "application/json",
        "Content-Type": content_type,
    }

    try:
        resp = requests.post(url, headers=headers, data=audio_bytes, timeout=120)
    except requests.RequestException as e:
        return jsonify({"error": "Erro ao comunicar com a API da Hugging Face.", "details": str(e)}), 500

    if resp.status_code != 200:
        try:
            body = resp.json()
        except ValueError:
            body = resp.text

        if resp.status_code == 503 and isinstance(body, dict) and body.get("estimated_time"):
            return jsonify({
                "error": "Modelo está sendo carregado",
                "message": "O modelo está inicializando. Tente novamente em alguns segundos.",
                "estimated_time": body.get("estimated_time"),
            }), 503
        if resp.status_code == 404:
            return jsonify({
                "error": "Modelo ou endpoint não encontrado",
                "message": "Verifique se HF_MODEL e HF_API_URL estão corretos ou se o modelo está disponível para inferência.",
                "requested_url": url,
                "status_code": resp.status_code,
                "body": body,
            }), 404
        if resp.status_code == 410:
            return jsonify({
                "error": "Endpoint antigo",
                "message": "A Hugging Face migrou para o router.huggingface.co/hf-inference. Atualize sua configuração.",
                "status_code": resp.status_code,
                "body": body,
            }), 410
        if resp.status_code == 403:
            return jsonify({
                "error": "Permissão insuficiente",
                "message": "Gere um token fine-grained com a permissão 'Make calls to Inference Providers'.",
                "status_code": resp.status_code,
                "body": body,
            }), 403
        return jsonify({
            "error": "API retornou erro",
            "status_code": resp.status_code,
            "body": body,
        }), resp.status_code

    try:
        result = resp.json()
    except ValueError:
        return jsonify({"error": "Resposta inválida da API da Hugging Face.", "body": resp.text}), 500

    # Many whisper models return {'text': '...'}
    text = None
    if isinstance(result, dict) and "text" in result:
        text = result.get("text")
    elif isinstance(result, str):
        text = result

    return jsonify({"text": text, "raw": result})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
