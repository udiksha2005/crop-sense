# CropSense - Production Dockerfile (Multi-stage, CPU-only, non-root)
# Stage 1: Build venv, install CPU-only dependencies, and provision/verify weights.
# MODEL_WEIGHTS_URL stays strictly inside the builder stage and never enters the final image.
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install CPU-only PyTorch/torchvision strictly from the PyTorch CPU index first
RUN pip install --index-url https://download.pytorch.org/whl/cpu \
    torch==2.10.0+cpu \
    torchvision==0.25.0+cpu

# Install remaining pinned production dependencies
COPY backend/requirements-prod.txt /tmp/requirements-prod.txt
RUN pip install -r /tmp/requirements-prod.txt

WORKDIR /app
COPY backend /app/backend

# Build-time only provisioning arg (never promoted to ENV or copied to runtime stage).
# Fails fast if the verified 134-class checkpoint is absent, wrong-sized, or hash-mismatched.
ARG MODEL_WEIGHTS_URL=""
RUN MODEL_WEIGHTS_URL="${MODEL_WEIGHTS_URL}" python -m backend.utils.download_weights && \
    python -m backend.utils.verify_model_artifact

# Stage 2: Clean runtime image with no build args or secret URLs in layers/history
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8000 \
    DEBUG=false \
    DATABASE_URL=sqlite:////tmp/cropsense/cropsense_prod.db \
    UPLOAD_DIRECTORY=/tmp/cropsense/uploads \
    PERSIST_UPLOADS=false \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    MALLOC_ARENA_MAX=2

WORKDIR /app

# Create non-root user and writable ephemeral/log directories
RUN groupadd --gid 1000 cropsense && \
    useradd --uid 1000 --gid 1000 --create-home --shell /bin/sh cropsense && \
    mkdir -p /tmp/cropsense/uploads/original /tmp/cropsense/uploads/processed /app/backend/logs

COPY --from=builder --chown=cropsense:cropsense /opt/venv /opt/venv
COPY --from=builder --chown=cropsense:cropsense /app/backend /app/backend
COPY --chown=cropsense:cropsense frontend /app/frontend

RUN chown -R cropsense:cropsense /tmp/cropsense /app/backend/logs

USER cropsense

EXPOSE 8000

# Single Uvicorn worker keeps MobileNetV2 RAM footprint low and avoids SQLite write contention.
# exec forwards SIGTERM directly to Uvicorn for graceful shutdown.
CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
