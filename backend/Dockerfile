# Tang 1: tai model embedding goc (470 MB), tao ban nen va doi chieu voi ban goc.
# Chi chep dung cac tep can thiet de Docker dung lai duoc tang nay khi sua code khac.
FROM python:3.12-slim AS embedding-model
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /workspace/backend
COPY backend/requirements.txt backend/requirements-embedding.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-embedding.txt "onnx>=1.17,<2"
COPY backend/app/__init__.py ./app/
COPY backend/app/core/__init__.py backend/app/core/errors.py ./app/core/
COPY backend/app/services/__init__.py backend/app/services/query_embedding.py backend/app/services/local_embedding.py ./app/services/
COPY backend/scripts/build_compact_e5.py backend/scripts/prepare_local_e5_bundle.py backend/scripts/e5_base_bundle.json ./scripts/
RUN python scripts/build_compact_e5.py

# Tang 2: anh chay that, chi nhan ban nen (khoang 180 MB).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MALLOC_ARENA_MAX=2
# Thong tin cua model nam san trong anh. Bat/tat bang EMBEDDING_PROVIDER (mac dinh tat).
ENV EMBEDDING_MODEL=intfloat/multilingual-e5-small \
    EMBEDDING_DIMENSIONS=384 \
    EMBEDDING_VERSION=e5-local-v1-6b2fce1c401f782b71ed35d3c4808b2858a0c13e2fb649affcb06577af346314 \
    EMBEDDING_LOCAL_MODEL_DIR=backend/models/multilingual-e5-small-compact \
    EMBEDDING_CPU_THREADS=1
WORKDIR /workspace/backend
COPY backend/requirements.txt backend/requirements-embedding.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-embedding.txt
COPY --from=embedding-model /workspace/backend/models ./models
COPY backend/app ./app
COPY backend/scripts ./scripts
COPY backend/db ./db
COPY backend/rag ./rag
COPY data_pipeline/Prompt_Socratic /workspace/data_pipeline/Prompt_Socratic
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
