FROM python:3.11-slim
ENV HF_HOME=/models PYTHONUNBUFFERED=1
# CPU wheels: the CUDA build adds several GB this host cannot use.
RUN pip install --no-cache-dir torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
# qwen-tts (Apache-2.0) installed without deps to skip gradio (demo UI only); its runtime deps pinned here.
RUN pip install --no-cache-dir --no-deps "qwen-tts==0.1.1" \
 && pip install --no-cache-dir "transformers==4.57.3" "accelerate==1.12.0" librosa soundfile sox onnxruntime einops \
    "fastapi>=0.115" "uvicorn[standard]>=0.32"
# Bake weights into the image (PRD 9.4: no download at boot). Apache-2.0, not gated; pinned revision.
RUN python -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice', revision='85e237c12c027371202489a0ec509ded67b5e4b5', local_dir='/models/qwen3-tts-0.6b-customvoice')" \
 && rm -rf /models/qwen3-tts-0.6b-customvoice/.cache && chmod -R a+rX /models
COPY workers/_contract /src/contract
RUN pip install --no-cache-dir /src/contract
WORKDIR /app
COPY workers/global-qwen3/handler.py ./
ENV HF_HUB_OFFLINE=1 OMP_NUM_THREADS=12 TORCH_THREADS=12 NUMBA_CACHE_DIR=/tmp/numba HOME=/tmp
USER nobody
EXPOSE 9000
CMD ["sh", "-c", "uvicorn handler:app --host 0.0.0.0 --port 9000 --workers ${WEB_CONCURRENCY:-1}"]
