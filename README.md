# Transcriber Flask App

App em Flask que envia arquivos de áudio para o novo router da Hugging Face (`https://router.huggingface.co/hf-inference/<modelo>`) para transcrição automática de fala.

## Pré-requisitos
- Python 3.8+
- Uma variável de ambiente `HF_TOKEN` com um token válido da Hugging Face

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

1. Configure as variáveis de ambiente (via `export` ou criando um arquivo `.env` na raiz do projeto):

```bash
export HF_TOKEN="seu_token_aqui"
export HF_MODEL="openai/whisper-large-v3-turbo"  # opcional: troque por outro modelo compatível
# export HF_API_URL="https://router.huggingface.co/hf-inference/models"  # opcional
```

Exemplo de `.env`:

```
HF_TOKEN=seu_token_aqui
HF_MODEL=openai/whisper-large-v3-turbo
# HF_API_URL=https://router.huggingface.co/hf-inference/models
```

2. Rode o app:

```bash
python app.py
```

3. Abra `http://localhost:5000` no navegador e envie um arquivo de áudio.

Opcional: você pode testar o mesmo endpoint diretamente com `curl`:

```bash
curl -X POST \
  -H "Authorization: Bearer $HF_TOKEN" \
  --data-binary @sample1.flac \
  "${HF_API_URL:-https://router.huggingface.co/hf-inference/models}/${HF_MODEL:-openai/whisper-large-v3-turbo}"
```

## Observações
- O app envia diretamente para a URL definida em `HF_API_URL` (por padrão `https://router.huggingface.co/hf-inference/models/<modelo>`) usando o token configurado.
- Formatos validados na interface: WAV, MP3, M4A, FLAC, OGG e WEBM.
