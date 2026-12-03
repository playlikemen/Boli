FROM python:3.11-slim
ENV HF_HOME=/models PYTHONUNBUFFERED=1
# Official KittenML wheel from the GitHub release (Apache-2.0). The PyPI package named "kittentts" is a
# third-party upload, not KittenML's. --no-deps keeps out misaki[en]'s spacy-curated-transformers, which
# would pull torch; the ONNX path needs none of it.
RUN pip install --no-cache-dir --no-deps \
      "https://github.com/KittenML/KittenTTS/releases/download/0.8.1/kittentts-0.8.1-py3-none-any.whl" \
      "misaki==0.9.4" \
 && pip install --no-cache-dir addict regex num2words spacy espeakng-loader phonemizer-fork onnxruntime soundfile \
      numpy huggingface_hub "fastapi>=0.115" "uvicorn[standard]>=0.32"
# Bake weights into the image (PRD 9.4: no download at boot). Apache-2.0, not gated; pinned revision.
RUN python -c "from huggingface_hub import snapshot_download as s; s('KittenML/kitten-tts-nano-0.8-fp32', revision='e73cfb095bd949c786ccdcf3b8ab04eb36c47442', local_dir='/models/kitten-tts-nano-0.8')" \
 && rm -rf /models/kitten-tts-nano-0.8/.cache && chmod -R a+rX /models
COPY workers/_contract /src/contract
RUN pip install --no-cache-dir /src/contract
WORKDIR /app
COPY workers/lite-kitten/handler.py ./
ENV HF_HUB_OFFLINE=1 OMP_NUM_THREADS=1 ORT_THREADS=1 HOME=/tmp
USER nobody
EXPOSE 9000
# One small model copy (~60 MB) per process; WEB_CONCURRENCY processes serve requests in parallel.
CMD ["sh", "-c", "uvicorn handler:app --host 0.0.0.0 --port 9000 --workers ${WEB_CONCURRENCY:-4}"]
