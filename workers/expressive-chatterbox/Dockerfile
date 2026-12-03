FROM python:3.11-slim
ENV HF_HOME=/models PYTHONUNBUFFERED=1
# CPU wheels: the CUDA build adds several GB this host cannot use.
RUN pip install --no-cache-dir torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir "chatterbox-tts==0.1.7" "fastapi>=0.115" "uvicorn[standard]>=0.32"
# Bake weights into the image (PRD 9.4: no download at boot). MIT licence, ResembleAI/chatterbox.
RUN python -c "from chatterbox.mtl_tts import ChatterboxMultilingualTTS; ChatterboxMultilingualTTS.from_pretrained(device='cpu')"
COPY workers/_contract /src/contract
RUN pip install --no-cache-dir /src/contract
WORKDIR /app
COPY workers/expressive-chatterbox/handler.py ./
COPY workers/expressive-chatterbox/voices ./voices
ENV HF_HUB_OFFLINE=1 OMP_NUM_THREADS=12 TORCH_THREADS=12 NUMBA_CACHE_DIR=/tmp/numba HOME=/tmp
USER nobody
EXPOSE 9000
# One model copy is ~3 GB of RAM; scale with WEB_CONCURRENCY when the host has room.
CMD ["sh", "-c", "uvicorn handler:app --host 0.0.0.0 --port 9000 --workers ${WEB_CONCURRENCY:-1}"]
