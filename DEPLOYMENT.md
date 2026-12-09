# Deployment

## Docker image (frontend + backend in one container)

`backend/Dockerfile` is a two-stage build:

1. a `node:22-alpine` stage runs `npm ci && npm run build` on `frontend/`;
2. the `python:3.13-slim` runtime copies the built UI to `/app/static`, and
   FastAPI serves it at `/`, next to the API routes (`/health`,
   `/model-info`, `/predict`, `/docs`).

The UI and API share one origin, so no CORS or `VITE_API_URL` is needed in
production, and the hosting platform only has to expose one port. On startup
the app downloads the model tagged `champion` from the DagsHub MLflow
registry, so it needs network access and a DagsHub token. The listening port
comes from `$PORT` (default `8000`), as Render, Cloud Run and Azure Container
Apps expect.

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
docker build -f backend/Dockerfile -t used-car-app .
```

### 3. Run

```bash
docker run --rm -p 8000:8000 --env-file backend/.env --name used-car-app used-car-app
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

Open the app: <http://localhost:8000> · API docs: <http://localhost:8000/docs>

### 5. Local development (hot reload)

Run the two halves separately: the backend on `:8000` and the Vite dev server
on `:5173`. The dev server calls `http://localhost:8000` by default (override
with `VITE_API_URL` in `frontend/.env`), and `CORS_ORIGINS` allows it.

```bash
# terminal 1 (repo root, Python venv active)
cd backend && uvicorn app.main:app --reload --port 8000

# terminal 2
cd frontend && npm install && npm run dev   # http://localhost:5173
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Container hangs on start, logs show a DagsHub login link | No token. Set `DAGSHUB_USER_TOKEN` in `backend/.env`. |
| `/health` returns 503 | Model still downloading (wait) or the download failed (check logs and the token). |
| `No module named 'sklearn'` | `scikit-learn` missing from `backend/requirements.txt`. |
| Browser shows a CORS error | Add the frontend's origin to `CORS_ORIGINS`. |
| `COPY backend/requirements.txt` not found | Build was started inside `backend/`. Run it from the repo root with `-f backend/Dockerfile .` |

## Model source settings

| Variable | Default | Purpose |
|---|---|---|
| `MODEL_SOURCE` | `registry` | `registry` loads the version holding the `champion` alias from MLflow. `local` loads a model folder from disk and is only for CI smoke tests. |
| `MODEL_PATH` | | Folder of a saved MLflow model (with `MODEL_SOURCE=local`). |
| `MODEL_VERSION` | `local` | Version string reported by `/model-info` and `/predict` in local mode. |

Never set `MODEL_SOURCE=local` in staging or production: those must serve the
approved champion from the registry.

### Model dependencies

`backend/requirements.txt` pins `mlflow`, `scikit-learn`, `numpy`, `pandas` and
`scipy` to the versions the champion was logged with. A pickled scikit-learn
pipeline only loads reliably with the same scikit-learn version, so retrain with
these versions, and change the pins only together with a newly trained model.
