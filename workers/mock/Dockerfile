FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir "fastapi>=0.115" "uvicorn[standard]>=0.32" "pydantic>=2"
COPY workers/_contract /contract
RUN pip install --no-cache-dir /contract
COPY workers/mock/handler.py .
USER nobody
CMD ["uvicorn", "handler:app", "--host", "0.0.0.0", "--port", "9000"]
