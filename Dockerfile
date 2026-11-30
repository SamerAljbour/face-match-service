FROM mambaorg/micromamba:2.8.1

WORKDIR /app

USER root
RUN mkdir -p /app/models /opt/models/huggingface \
    && chown -R "$MAMBA_USER" /app /opt/models
USER $MAMBA_USER

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/opt/models/huggingface \
    TRANSFORMERS_OFFLINE=1

RUN micromamba install -y -n base -c conda-forge \
    python=3.11 \
    pip \
    curl \
    dlib \
    face_recognition=1.3.0 \
    face_recognition_models=0.3.0 \
    setuptools=80.10.2 \
    && micromamba clean --all --yes

COPY services/image-moderation/requirements.txt ./requirements.txt
RUN micromamba run -n base python -m pip install --no-cache-dir -r requirements.txt \
    && micromamba run -n base python -c "import face_recognition"

RUN micromamba run -n base curl --fail --location --retry 3 \
      "https://huggingface.co/opencv/opencv_zoo/resolve/d4938dfc9d4ec5d098bfa33e98b3f3345a236586/models/face_detection_yunet/face_detection_yunet_2023mar.onnx" \
      --output models/face_detection_yunet_2023mar.onnx \
    && echo "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4  models/face_detection_yunet_2023mar.onnx" | sha256sum --check \
    && TRANSFORMERS_OFFLINE=0 micromamba run -n base python -c "from transformers import pipeline; pipeline('zero-shot-image-classification', model='openai/clip-vit-base-patch32', revision='3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268', device=-1); pipeline('image-classification', model='desireemcv/vit-face-real-vs-fake', revision='7666fd9', device=-1); pipeline('image-classification', model='Falconsai/nsfw_image_detection', revision='93173218e15260d257912a3357b1ea34cdda5b68', device=-1)"

COPY services/image-moderation/moderation ./moderation

CMD ["sh", "-c", "exec uvicorn moderation.main:app --host 0.0.0.0 --port \"${PORT:-10000}\" --workers 1"]
