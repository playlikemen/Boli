FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir "kokoro>=0.9.4" "misaki[en]>=0.9.4" "fastapi>=0.115" "uvicorn[standard]>=0.32" soundfile \
 && python -m spacy download en_core_web_sm
COPY workers/_contract /contract
RUN pip install --no-cache-dir /contract
ENV HF_HOME=/models
# Bake weights and voicepacks into the image; no download at boot (PRD section 9.4).
RUN python -c "from huggingface_hub import hf_hub_download as d; r='hexgrad/Kokoro-82M'; [d(r,f) for f in ['config.json','kokoro-v1_0.pth']+[f'voices/{v}.pt' for v in ['hf_alpha','hf_beta','hm_omega','hm_psi','af_heart','bm_george']]]" \
 && chmod -R a+rX /models
ENV HF_HUB_OFFLINE=1
COPY workers/flash-kokoro/handler.py .
USER nobody
ENV OMP_NUM_THREADS=1
# one model copy per process; WEB_CONCURRENCY processes serve requests in parallel
CMD ["sh", "-c", "uvicorn handler:app --host 0.0.0.0 --port 9000 --workers ${WEB_CONCURRENCY:-3}"]
