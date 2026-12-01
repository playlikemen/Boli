FROM python:3.12-slim
WORKDIR /app
COPY packages/billing /src/billing
COPY apps/control-api /src/control
RUN pip install --no-cache-dir /src/billing /src/control
USER nobody
CMD ["uvicorn", "boli_control.main:app", "--host", "0.0.0.0", "--port", "8001"]
