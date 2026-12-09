# Deployment

## Backend Docker image

The image contains the FastAPI app only. On startup it downloads the model
tagged `champion` from the DagsHub MLflow registry, so it needs network
access and a DagsHub token.

### 1. Create `backend/.env`

```text
DAGSHUB_USER_TOKEN=<your DagsHub personal access token>
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Get a token at <https://dagshub.com/user/settings/tokens>. The file is
git-ignored; `backend/.env.example` shows the format.

### 2. Build

Run from the repository root (the Dockerfile copies `backend/...`, so the
root must be the build context):

```bash
docker build -f backend/Dockerfile -t used-car-backend .
```

### 3. Run

```bash
docker run --rm -p 8000:8000 --env-file backend/.env --name used-car-backend used-car-backend
```

or, with Docker Compose:

```bash
docker compose up --build
```

The first start takes a little while because the model is downloaded.
Watch the logs for `Loaded used-car-price-model version N`.

### 4. Check

```bash
curl http://localhost:8000/health        # {"status":"ready"}
curl http://localhost:8000/model-info
```

Interactive docs: <http://localhost:8000/docs>

### 5. Connect the frontend

In `frontend/.env`:

```text
VITE_API_URL=http://localhost:8000
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Container hangs on start, logs show a DagsHub login link | No token. Set `DAGSHUB_USER_TOKEN` in `backend/.env`. |
| `/health` returns 503 | Model still downloading (wait) or the download failed (check logs and the token). |
| `No module named 'sklearn'` | `scikit-learn` missing from `backend/requirements.txt`. |
| Browser shows a CORS error | Add the frontend's origin to `CORS_ORIGINS`. |
| `COPY backend/requirements.txt` not found | Build was started inside `backend/`. Run it from the repo root with `-f backend/Dockerfile .` |
