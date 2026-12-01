# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li
#
# Emory Compass API image. The bundled catalog, the embedding model and the
# search index are all built into the image, so a container starts without
# network access to Supabase or Hugging Face and its index always matches its
# catalog. Publishing catalog changes = commit seed_catalog.json and redeploy.
#
# Build:  docker build -t emory-compass-api .
# Run:    docker run -p 7860:7860 -e FRONTEND_ORIGIN=https://your-site.vercel.app emory-compass-api

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/backend \
    HF_HOME=/app/.cache/huggingface \
    COMPASS_CATALOG_SOURCE=json \
    COMPASS_LLM_MODE=auto \
    PORT=7860

WORKDIR /app

# CPU-only PyTorch keeps the image about 2 GB smaller than the default CUDA wheel.
RUN pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu

COPY backend/requirements.txt backend/requirements.txt
RUN pip install -r backend/requirements.txt

COPY backend backend

# Download the embedding model and build the FAISS index and reranker for the
# bundled catalog. This is the same step as `make assets`.
RUN python -m app.agent.prepare_assets

# Hugging Face Spaces runs containers as user 1000.
RUN useradd --uid 1000 --create-home compass && chown -R compass /app
USER compass

EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/health', timeout=4)"

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
