FROM mambaorg/micromamba:2.8.1

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN micromamba install -y -n base -c conda-forge \
    python=3.11 \
    pip \
    dlib \
    face_recognition=1.3.0 \
    face_recognition_models=0.3.0 \
    setuptools=80.10.2 \
    && micromamba clean --all --yes

COPY requirements.txt ./requirements.txt
RUN micromamba run -n base python -m pip install --no-cache-dir -r requirements.txt \
    && micromamba run -n base python -c "import face_recognition"

COPY face_match ./face_match

CMD ["sh", "-c", "exec micromamba run -n base uvicorn face_match.main:app --host 0.0.0.0 --port \"${PORT:-10000}\" --workers 1"]

