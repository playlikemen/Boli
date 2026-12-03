FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY workers/_contract /src/contract
COPY packages/billing /src/billing
COPY packages/textnorm /src/textnorm
COPY apps/inference-gateway /src/gateway
RUN pip install --no-cache-dir /src/contract /src/billing /src/textnorm /src/gateway
USER nobody
CMD ["uvicorn", "boli_gateway.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
