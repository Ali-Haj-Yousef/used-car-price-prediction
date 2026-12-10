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

## Workflows and their triggers

| Workflow | Trigger | What it does |
|---|---|---|
| `ci.yml` | Pull request into `dev`, `staging` or `main` | Lint, backend and frontend tests, Docker build, container smoke test with a test model |
| `staging.yml` | Push (merged PR) to `staging` | Builds the release candidate, runs it in Actions against the real registry, smoke-tests it with the champion version |
| `deploy.yml` | Push (merged PR) to `main` | Builds and pushes `ghcr.io/ali-haj-yousef/used-car-price-prediction:<commit-sha>`, verifies that image against the champion, deploys that tag to Render, waits until `/model-info` reports the new commit, then smoke-tests the live URL |

Every image is tagged with the full commit SHA, and `/model-info` returns the
`commit` the running image was built from, so the live service can always be
traced back to its commit.

### Model workflows (manual)

| Workflow | Trigger | What it does |
|---|---|---|
| `ct.yml` | Actions tab, inputs `dataset_version`, `registered_model`, `force_retrain` | Pulls the DVC release from Azure, validates it, scores the champion, retrains if the rule triggers, then promotes the candidate or keeps the champion (see `ml/README_experiments.md`). For the production model it redeploys and verifies with a live prediction; for the staging model it loads the new champion and checks real predictions. |
| `rollback.yml` | Actions tab, inputs `version`, `registered_model` | Moves the `champion` alias back to an earlier approved version, then redeploys and verifies like CT |

Both share the `deploy-production` lock with `deploy.yml`, so two production
changes never run at the same time.

### If the app does not become ready after a model change

The app resolves the `champion` alias when it starts. After CT promotes a new
version (or a rollback moves the alias), the workflow redeploys the **same image**
on Render so it reloads the model, then waits until `/model-info` reports the new
version and runs a live prediction.

- If the new model cannot load, `/health` never returns 200, so Render does not
  switch traffic: **the previous release keeps serving the previous model**.
- The workflow fails at "Redeploy production and verify" after 15 minutes. CT then
  runs "Restore the previous champion", which moves the alias back so the registry
  matches what production is actually serving.
- To restore manually at any time, run **Rollback model** with the previous version
  number, or locally: `python ml/src/rollback.py --version <n>` followed by
  `scripts/redeploy_and_verify.sh <n>`.

## Production on Render (one-time setup)

1. **Repository secrets and variables** (GitHub > Settings > Secrets and variables > Actions):
   - secret `DAGSHUB_USER_TOKEN`: a DagsHub token that can read the model registry;
   - secret `RENDER_DEPLOY_HOOK`: added in step 4;
   - variable `PRODUCTION_URL`: added in step 4.
2. **Publish the first image.** Merge to `main` (or run *Deploy* by hand from the
   Actions tab). Without `RENDER_DEPLOY_HOOK` the workflow builds, verifies and pushes
   the image, then stops with a warning.
3. **Make the image pullable.** GitHub > your profile/organisation > Packages >
   `used-car-price-prediction` > Package settings > Change visibility > Public.
   (Or keep it private and give Render a registry credential with a GitHub token
   that has `read:packages`.)
4. **Create the Render service.** Render Dashboard > New > Web Service > Existing Image:
   - image URL `ghcr.io/ali-haj-yousef/used-car-price-prediction:latest`;
   - environment variable `DAGSHUB_USER_TOKEN` (the same token);
   - Settings > Health Check Path: `/health`;
   - copy Settings > Deploy Hook into the `RENDER_DEPLOY_HOOK` secret, and the
     service URL (`https://<name>.onrender.com`) into the `PRODUCTION_URL` variable.

   Render supplies `$PORT`; the image listens on it. The free plan sleeps after
   inactivity, so the first request after a pause takes about a minute.
5. **Deploy.** Re-run *Deploy* from the Actions tab. From now on every merge to `main`
   deploys automatically.

### If the app does not become ready after a change

Render switches traffic only after the new instance passes the `/health` check,
and `/health` returns 200 only once the champion model is loaded. If the new
image or model cannot load, the deploy fails, the previous release keeps
serving, and the *Deploy* workflow fails at "Wait until production runs this
commit". Fix forward, or redeploy a previous image by its SHA tag from the Render
dashboard (Manual Deploy) or with the deploy hook and `imgURL`.

## Reproducing a deployment

```bash
docker pull ghcr.io/ali-haj-yousef/used-car-price-prediction:<commit-sha>
docker run -p 8000:8000 -e DAGSHUB_USER_TOKEN=<token> ghcr.io/ali-haj-yousef/used-car-price-prediction:<commit-sha>
scripts/smoke_test.sh http://localhost:8000 "$(python scripts/champion_version.py)"
```

## The twelve-factor app

How this project applies each factor (<https://12factor.net>).

| # | Factor | How we apply it |
|---|---|---|
| I | **Codebase** | One Git repository holds the app, tests, ML code, docs and workflows. The same commit becomes one Docker image, which runs in CI, in the staging check and in production on Render: one codebase, many deploys. |
| II | **Dependencies** | Declared explicitly: `backend/requirements.txt` (model libraries pinned to the versions the champion was trained with) and `frontend/package-lock.json` (installed with `npm ci`). The Docker image installs them in isolation; nothing relies on system packages. |
| III | **Config** | Everything that changes between environments is an environment variable: `DAGSHUB_USER_TOKEN`, `MLFLOW_TRACKING_URI`, `CORS_ORIGINS`, `PORT`, `MODEL_SOURCE` / `MODEL_PATH` (CI test model only). Locally they come from the git-ignored `backend/.env`, in GitHub Actions from repository secrets, on Render from its environment settings. No config or secret is baked into the image. |
| IV | **Backing services** | The MLflow model registry (DagsHub), the DVC storage (Azure Blob) and the image registry (GHCR) are attached resources, reached by URL and credentials from config. Pointing `MLFLOW_TRACKING_URI` to another MLflow server needs no code change. |
| V | **Build, release, run** | **Build:** the Dockerfile compiles the React app and installs the Python dependencies into an image. **Release:** that image, tagged with the commit SHA, combined with Render's runtime config. **Run:** Render starts the container. Each stage happens in its own workflow step; a running release is never modified, only replaced. The model is resolved from the `champion` alias when the process starts, so a model change is applied by restarting the release, not by rebuilding. |
| VI | **Processes** | The app is stateless: it keeps only the loaded model in memory (read-only) and stores nothing between requests. Any instance can serve any request. |
| VII | **Port binding** | The container is self-contained: uvicorn serves both the API and the built web UI on the port given in `$PORT` (default 8000). No external web server is needed. |
| VIII | **Concurrency** | Scale out by running more identical containers behind Render's load balancer, since processes share nothing. Limited relevance here: the free plan runs a single instance, which is enough for coursework traffic. |
| IX | **Disposability** | Containers start in seconds plus the model download, and report ready on `/health` only once the model is loaded. Render switches traffic only to a healthy instance. uvicorn runs as the container's main process (`exec`), so it receives the stop signal and shuts down cleanly. |
| X | **Dev/prod parity** | The same image and the same pinned libraries run locally (`docker compose up`), in CI, in the staging check and in production. The remaining differences are the data behind the config: CI uses a small test model, while staging and production use the real champion. |
| XI | **Logs** | The app writes logs to stdout/stderr only (uvicorn access logs, model loading messages). Docker and Render collect them; the app never manages log files. |
| XII | **Admin processes** | One-off tasks run as separate commands from the same codebase and dependencies: `ml/src/train_model.py` (training), `ml/src/check_model.py` (model checks), `ml/src/set_champion.py` (moving the alias), `scripts/champion_version.py` and `scripts/smoke_test.sh`. Limited relevance for the web app itself, which has no database migrations. |
