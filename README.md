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
