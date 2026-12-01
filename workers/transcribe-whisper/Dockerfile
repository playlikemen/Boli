FROM python:3.12-slim
WORKDIR /app
# Audio is decoded with ffmpeg, not PyAV: av>=15 dropped an argument faster-whisper still passes.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "faster-whisper>=1.1" "fastapi>=0.115" "uvicorn[standard]>=0.32"
COPY workers/_contract /contract
RUN pip install --no-cache-dir /contract
ENV HF_HOME=/models
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')" \
 && chmod -R a+rX /models
ENV HF_HUB_OFFLINE=1
COPY workers/transcribe-whisper/handler.py .
USER nobody
ENV OMP_NUM_THREADS=1
# one model copy per process; WEB_CONCURRENCY processes serve requests in parallel
CMD ["sh", "-c", "uvicorn handler:app --host 0.0.0.0 --port 9000 --workers ${WEB_CONCURRENCY:-3}"]
