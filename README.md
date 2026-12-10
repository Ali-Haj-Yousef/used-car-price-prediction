## Git Workflow

We use a branch-based development workflow to organize collaboration and maintain code quality.

### Long-lived branches

- `main`: Contains the production-ready version of the project.
- `staging`: Used to validate release candidates before production.
- `dev`: Integrates features developed by the team.

### Feature development

1. Create short-lived branches from `dev` using the `feature/*` naming convention.
2. Implement and test the assigned feature.
3. Push the feature branch to GitHub.
4. Open a pull request targeting `dev`.
5. Review the changes and merge only after the required CI checks pass.

### Release process

1. Merge integrated changes from `dev` into `staging` through a pull request.
2. Validate the release candidate in `staging`.
3. Open a pull request from `staging` into `main`.
4. Merge only after the required checks pass and the release is ready for production.

### Branch protection

The `dev`, `staging`, and `main` branches are protected. Changes must go through pull requests and satisfy the configured CI checks.

### Branch naming examples

- `feature/ml-training`
- `feature/fastapi-backend`
- `feature/frontend`
- `feature/dvc-integration`
- `feature/github-actions`

## Continuous integration

`.github/workflows/ci.yml` runs on every pull request into `dev`, `staging` or `main`
(and can be started by hand from the Actions tab):

| Job | What it checks |
|---|---|
| Backend tests and lint | `ruff check backend ml`, then `pytest` (API, input validation, champion-alias model loading) |
| Frontend tests and build | `npm test` (Vitest) and `npm run build` |
| Docker build and smoke test | Builds `backend/Dockerfile`, creates a small test model inside the image, starts the container with it and runs `scripts/smoke_test.sh` (health, model version, a real prediction, a rejected bad input, the web UI) |

The smoke test needs no DagsHub credentials: the container is started with
`MODEL_SOURCE=local`. Branch protection on `dev`, `staging` and `main` requires
all three jobs to pass before a pull request can merge.

Run the same checks locally:

```bash
ruff check backend ml && pytest                    # backend (Python 3.12 venv)
cd frontend && npm test && npm run build           # frontend
scripts/smoke_test.sh http://localhost:8000        # against a running container
```

## Deployment workflows

| Branch | Workflow | Result |
|---|---|---|
| PR into `dev` / `staging` / `main` | `ci.yml` | Required checks; a failing PR cannot merge |
| merge into `staging` | `staging.yml` | Release candidate validated in a container against the champion model |
| merge into `main` | `deploy.yml` | Image `ghcr.io/ali-haj-yousef/used-car-price-prediction:<sha>` deployed to Render and smoke-tested live |
| manual (Actions tab), input `dataset_version` | `ct.yml` | Continuous training: fetch and validate the DVC release, score the champion, retrain if the rule triggers, promote or keep the champion, verify |
| manual (Actions tab), input `version` | `rollback.yml` | Move the `champion` alias back to an earlier approved version and verify it |

Both manual workflows have a `registered_model` input. The default,
`used-car-price-model-staging`, is used for demonstrations and never changes the
production model or the live site. Choosing `used-car-price-model` acts on
production: a candidate must beat the current champion, and production is
redeployed and checked with a live prediction. See
[ml/README_experiments.md](ml/README_experiments.md) for the rules.

Setup and recovery steps are in [DEPLOYMENT.md](DEPLOYMENT.md).
