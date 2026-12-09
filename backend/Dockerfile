# One image serves both the React UI and the FastAPI inference API.
# Build context is the repository root:
#   docker build -f backend/Dockerfile -t used-car-app .

# ---------- Stage 1: build the React frontend ----------
FROM node:22-alpine AS frontend

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund --fetch-retries=5 --fetch-timeout=120000

COPY frontend/ ./

# Empty = the UI calls the API on the same origin it is served from.
ARG VITE_API_URL=""
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build


# ---------- Stage 2: Python runtime ----------
FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PIP_RETRIES=10 \
    PORT=8000

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
# FastAPI serves this folder at "/" (see FRONTEND_DIR in app/main.py).
COPY --from=frontend /frontend/dist ./static

# Commit the image is built from; reported by /model-info so a deploy can be
# verified. Declared late so it does not invalidate the cached layers above.
ARG GIT_SHA=unknown
ENV APP_COMMIT=${GIT_SHA}

RUN useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# The model is downloaded from DagsHub on startup, so give it time before
# the container is reported unhealthy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
    CMD python -c "import os,urllib.request,sys; sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health', timeout=4).status == 200 else 1)"

# Hosting platforms (Render, Cloud Run, Azure) supply the port through $PORT.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
