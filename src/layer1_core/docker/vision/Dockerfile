FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    opencv-python-headless \
    pillow \
    ultralytics

COPY src /app/src
ENV PYTHONPATH=/app

CMD ["python", "src/layer1_core/engines/vision_engine.py"]
