FROM pytorch/pytorch:2.1.0-cuda12.1-cudnn8-runtime

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    pandas \
    opencv-python-headless \
    ultralytics \
    transformers \
    accelerate

COPY src /app/src
ENV PYTHONPATH=/app

# Default command (overridden by Orchestrator/Celery)
CMD ["python", "-c", "print('ML Worker Ready')"]
