FROM python:3.12-slim
WORKDIR /app
# libgl1/libglib2.0-0: required by opencv-contrib-python (pulled in via paddleocr),
# which links against libGL/libgthread even for headless OCR use.
# libgomp1: OpenMP runtime paddlepaddle's compiled core is linked against.
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Bakes PaddleOCR's model weights into the image so the container doesn't need
# network access to the model host at runtime, and the first request isn't slow.
COPY warm_ocr_models.py .
RUN python warm_ocr_models.py
COPY main.py .
# main.py reads these at import and refuses to start without them.
COPY docs/distilled ./docs/distilled
EXPOSE 8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
