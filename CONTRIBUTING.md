# Contributing to BDA-023

## Repository Setup
1. Clone the repository and create a feature branch:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. Follow [docs/INSTALLATION.md](docs/INSTALLATION.md) to set up Python and Node.js dependencies.

## Commit Conventions
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation updates
- `refactor:` Code refactoring without behavior changes
- `test:` Adding or updating tests

## Pull Request Workflow
1. Ensure the backend starts cleanly and `npm run build` succeeds in `main/app/frontend/`.
2. Do not commit `node_modules/`, `__pycache__/`, `.env`, or temporary files.
3. Reference any relevant issue or report in your PR description.
