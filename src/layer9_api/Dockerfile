FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/apt-lists/*

RUN pip install --no-cache-dir \
    fastapi \
    uvicorn \
    requests \
    python-multipart \
    PyYAML \
    jinja2 \
    httpx

COPY src /app/src

ENV PYTHONPATH=/app

EXPOSE 8080

CMD ["uvicorn", "src.layer9_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
