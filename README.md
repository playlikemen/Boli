# Boli

Voice infrastructure for Indian languages: one API for text-to-speech, transcription and consented voice cloning across Hindi, Hinglish and Indic languages, with consent records, provenance metadata and AI-disclosure built into every generation.

**Specification:** [docs/PRD.md](docs/PRD.md) is the single source of truth. `CLAUDE.md` and `AGENTS.md` are symlinks to it so coding agents load it automatically.

> Status: pre-M0. Benchmark and foundations in progress. Trademark and domain clearance not yet done.

## What runs today (preview)

Live at https://boli.campusloop.space (web) with the API under `/v1`.

| Piece | Path | State |
|---|---|---|
| Inference gateway | `apps/inference-gateway` | `/v1/audio/speech`, `/v1/models`, `/v1/voices`, `/v1/credits`, `/v1/health`; key auth, rate limits, error envelope |
| Credit ledger | `packages/billing` | reserve / commit / release, advisory lock, 402 on exhaustion |
| Schema + RLS | `packages/db/migrations` | tenancy, keys, ledger, usage, models, voices, consent trigger (R10), provenance, audit |
| Worker contract | `workers/_contract` | `/infer` schema |
| Mock worker | `workers/mock` | sine-tone audio; real engines wait on M0 benchmark |
| Web | `apps/web` | landing, docs, Studio demo, status |

Not yet: sign-up (Better Auth), payments, R2 storage, sweeper/reconciliation jobs, real GPU workers, Alembic.

## Run

```bash
cp infra/.env.example infra/.env   # fill in secrets
./infra/scripts/deploy.sh          # build, start, set app-role password, seed
docker compose -f infra/docker-compose.yml exec gateway python -m boli_gateway.admin create-org --name "Acme" --plan starter --grant 500000
docker compose -f infra/docker-compose.yml exec gateway python -m boli_gateway.admin create-key --org org_...
```

Web on `127.0.0.1:4910`, gateway on `127.0.0.1:4911`. Tunnel config: `infra/cloudflared/boli.yml.example`.
