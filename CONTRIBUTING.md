# Contributing to Boli

Thanks for helping. Boli is small on purpose, so a short read of the rules below saves review rounds.

## Before you start

- Read [docs/PRD.md](docs/PRD.md) sections 3 (hard rules), 9 (worker contract) and 12 (billing). A change that breaks a hard rule will not be merged.
- For anything larger than a bug fix, open an issue first so we can agree on the approach.
- Every model you add must have Apache-2.0 or MIT **weights**. Check the weights licence, not only the code licence. No AGPL or GPL code.

## Running it locally

```bash
./infra/scripts/init-env.sh
./infra/scripts/deploy.sh
```

Web app on http://localhost:4910, API on http://localhost:4911. After changing a service, rebuild just that one:

```bash
cd infra && docker compose up -d --build gateway   # or web, control-api, worker-flash, worker-transcribe
```

Tests and CI use `workers/mock`, which returns a sine wave and needs no model weights.

## Checks

CI runs these; run them before you push.

```bash
# Python: lint, format, worker import boundary
docker run --rm -v "$PWD:/src" -w /src ghcr.io/astral-sh/ruff:latest check .
docker run --rm -v "$PWD:/src" -w /src ghcr.io/astral-sh/ruff:latest format --check .
sh infra/scripts/import_lint.sh

# Web: types and production build
cd apps/web && pnpm install && pnpm typecheck
```

## Pull requests

- Keep each PR to one concern.
- Use [conventional commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `chore:`.
- Say which requirement ids (`F-xxx`) and rules (`Rxx`) from the spec the PR touches.
- A public endpoint change updates the docs page in the same PR.
- New tenant tables need a migration with row-level security in the same file.
- Never log input text, audio, API secrets or consent artefacts. Log character counts instead.

## Adding a model

1. Create `workers/<family>-<engine>/` with a `Dockerfile` and `handler.py` that implements `POST /infer` and `GET /healthz` from `workers/_contract`.
2. Bake the weights into the image. Workers must not download at boot.
3. Workers import only from `workers/_contract`. They never see a database or tenant id.
4. Add the model to `MODELS` in `apps/inference-gateway/boli_gateway/admin.py` with a public id that does not name the engine.
5. Add a row to [LICENSES.md](LICENSES.md) with the code licence, weights licence and source.

## Code of conduct

This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).
