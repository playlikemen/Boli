# Boli — Product Requirements & Build Specification

> **Single source of truth for humans and coding agents (Claude Code, Cursor, Windsurf, Copilot, any IDE agent).**
> Version 1.0 · 2026-11-30 · Owner: Anshu Aman · Formerly "NaadStack"
>
> To make agents load this automatically, copy or symlink it to the repo root as `CLAUDE.md` and `AGENTS.md`.

---

## 0. How to use this document

**If you are a coding agent, read sections 0, 3, 12 and 20 before writing any code.** They contain the rules that are expensive to get wrong.

- This file defines *what* to build, *why*, *in what order*, and *which rules may never be broken*.
- Sections marked **[HARD RULE]** are invariants. Never violate them, even if a task prompt seems to ask for it. Stop and ask instead.
- Sections marked **[DECIDED]** are closed. Do not re-litigate or substitute alternatives.
- Sections marked **[OPEN]** are unresolved. Use the stated default and leave a `TODO(open-question)` comment.
- Build strictly in the milestone order of section 19. Do not start a milestone until the previous one's acceptance criteria pass.
- When this file and a task prompt disagree, this file wins. When this file is silent, prefer the simplest thing that satisfies the acceptance criteria.
- Numbers labelled *verified* were read from primary sources on 2026-11-30. Numbers labelled *estimate* or *assumption* must be re-measured (section 19, Milestone 0).

### Decision status

| Topic | Status | Decision |
|---|---|---|
| Company / product name | **[DECIDED]** | **Boli** (Hindi: speech, dialect). Trademark and domain clearance NOT yet done |
| Fork an existing SaaS repo | **[DECIDED]** | No. Build the platform; borrow only inference-worker patterns |
| GPU provider | **[DECIDED]** | RunPod Serverless, 24GB class, scale-to-zero |
| Datastore | **[DECIDED]** | PostgreSQL only, plus Redis/Valkey for rate limits and queue |
| Object storage | **[DECIDED]** | Cloudflare R2 (zero egress) |
| Billing engine | **[DECIDED]** | Own credit ledger in Postgres. No Lago (AGPL-3.0) |
| Model licence policy | **[DECIDED]** | Only Apache-2.0 / MIT weights in production |
| Commercial wedge | **[OPEN]** default below | API as on-ramp; revenue from finished-minute audio production |
| Voice cloning at launch | **[OPEN]** default below | Not in P0. P1 only, behind a hard consent gate |
| Engine for cloning | **[OPEN]** | Chatterbox Multilingual, conditional on Milestone 0 benchmark |

---

## 1. Product summary

### 1.1 One sentence

Boli is voice infrastructure for Indian languages: one API for text-to-speech, transcription and consented voice cloning across Hindi, Hinglish and Indic languages, running on open models we host ourselves, with consent records, provenance metadata and AI-disclosure built into every generation.

### 1.2 The problem

Teams publishing Hindi and Hinglish audio at volume (edtech, coaching institutes, regional creators, agencies) have three bad options: hire voice artists (slow, roughly INR 500-2,000 per finished minute), use premium global APIs (expensive, weak on code-mixed speech), or self-host open models (GPU operations, licence risk, no compliance layer). Since 20 February 2026 Indian IT Rules also impose labelling, provenance and fast-takedown duties on synthetic audio services, and nobody sells compliance as a product feature.

### 1.3 The product, in three layers

1. **Boli Speech API** — developer on-ramp. OpenAI-compatible `/v1/audio/speech`. Priced per character.
2. **Boli Studio** — minimal no-code web app. Onboarding, demo, internal dogfooding. Deliberately not polished.
3. **Boli Production** — the commercial wedge. Script in, finished narrated audio with captions and a provenance manifest out. Priced per finished minute.

### 1.4 Positioning

"Compliant Indic and Hinglish audio production, with the API underneath."
Not "cheaper ElevenLabs". Not "Indian ElevenLabs".

### 1.5 Why not compete on price or on "Indian languages" alone

- Commodity floor: Kokoro-82M (Apache-2.0) is served commercially at roughly USD 0.65-0.80 per 1M characters *(verified)*. ElevenLabs lists USD 40-80 per 1M *(verified)*. Per-character pricing is deflating.
- Indian-language TTS is crowded: Sarvam (Bulbul v3 at INR 3.00 and v4 Flash at INR 2.00 per 1k characters, *verified*), Gnani (Vachana), Reverie (RevUp), Navana (Bodhi), plus free AI4Bharat weights.
- What is scarce: legal cleanliness, finished output, and workflow ownership. Boli sells those.

### 1.6 Non-goals (do not build; see section 21)

Voice marketplace, own foundation model, real-time conversational agents, speech-to-speech, video dubbing, sound-effect generation, audiobook product, white-label, multi-region, Kubernetes.

---

## 2. Users and jobs to be done

| Persona | Who | Job to be done | Primary surface | Success metric |
|---|---|---|---|---|
| **P1 Content lead** | Edtech / coaching-institute content manager, Tier-2/3 India | Turn lesson scripts into consistent Hindi/Hinglish audio at volume | Studio, Production | Finished minutes per month |
| **P2 Developer** | Indie dev or startup engineer building an Indian-language product | Add natural Hindi TTS in under 10 minutes | API, SDKs, docs | Time to first audio |
| **P3 Creator** | Regional YouTube / short-form operator | Cheap, compliant voiceovers that platforms will not flag | Studio | Clips per week |
| **P4 Enterprise buyer** | BFSI / edtech platform team | In-India processing, audit trail, SLA | Dedicated endpoint | Signed contract |
| **P5 Internal** | Boli's own content properties | Dogfood every feature under real load | API | Zero manual steps |
| **P6 Admin** | Boli operator | Inspect usage, adjust credits, handle abuse within legal deadlines | Admin console | Takedown under 3 hours |

**Initial target market:** P1, then P3. Not BFSI voice agents, not dubbing studios, not global developers.

---

## 3. Hard rules [HARD RULE]

These are invariants. A change that violates one must not be merged.

### 3.1 Architecture

- **R1.** Workers (`workers/*`) never import from `packages/db`, never connect to Postgres, and never receive tenant identity. Enforced by an import-lint CI check.
- **R2.** The inference gateway never bypasses row-level security. It connects with a database role that has `NOBYPASSRLS`.
- **R3.** Every model is reached only through the `/infer` worker contract (section 9). No model-specific code in the gateway or control API.
- **R4.** Public model ids (`boli-flash-1`) never expose upstream model names.

### 3.2 Money

- **R5.** Credit balance is never a mutable column. It is always derived from the append-only `credit_entries` table.
- **R6.** Every billable request writes exactly one `reserve` and exactly one resolution (`commit` and/or `release`) sharing a `reservation_id`.
- **R7.** Retried billing operations must be idempotent via database unique constraints, not application checks.
- **R8.** Exhausted credits return HTTP `402`, never `429`.
- **R9.** The free tier is blocked at its limit, never billed.

### 3.3 Consent, safety, compliance

- **R10.** No cloned voice may be created or used without an unrevoked row in `voice_consents`. Enforced in the database and tested by an automated test that attempts to bypass it.
- **R11.** Voice cloning requests return `202 Accepted` and enter human review. A clone is never usable synchronously.
- **R12.** Source audio uploaded for cloning is deleted within 24 hours of embedding extraction. Only the embedding and the consent artefact are retained. The deletion is written to `audit_log`.
- **R13.** Every generated clip has a `provenance_records` row.
- **R14.** Generations using a cloned voice of a real person force `disclosure` to include `audible`. This cannot be overridden by the caller.
- **R15.** Watermarking, where the engine supports it, stays enabled.
- **R16.** Abuse reports carry a `due_at` deadline and page a human. Legal deadlines: 3 hours (court/government order), 2 hours (non-consensual intimate imagery), 36 hours (unlawful-content grievance), 7 days (general grievance).

### 3.4 Licensing

- **R17.** Only models whose **weights** are Apache-2.0 or MIT may be deployed. A CI check fails the build if any row in `models` lacks an audited `weights_license`.
- **R18.** Never deploy: Fish Speech / OpenAudio (CC-BY-NC-SA), Fish Audio S2-pro (separate commercial licence), F5-TTS base weights (CC-BY-NC-4.0), Dhee-Indic-F5 (CC-BY-NC-4.0), NLLB-200, AudioLDM 2.
- **R19.** No AGPL-licensed code may be linked into or served as part of Boli. This excludes VoiceStudio and Lago.
- **R20.** CC-BY-4.0 models (NVIDIA Parakeet / Canary) require attribution and must not be used in any white-label path.

### 3.5 Security

- **R21.** API keys are stored only as SHA-256 hashes. The secret is shown once at creation.
- **R22.** No secrets in git. Pre-commit and CI secret scanning are mandatory.
- **R23.** Audio is served only through signed, expiring URLs. No public bucket listing.
- **R24.** Every admin action writes to `audit_log`.

---

## 4. Scope and functional requirements

Priority key: **P0** ships before any money is taken. **P1** before calling it production. **P2** only after revenue.

### 4.1 P0 — first revenue

| ID | Requirement | Acceptance criteria |
|---|---|---|
| F-001 | Sign up with email+password and Google; email verification required | Unverified accounts cannot create API keys |
| F-002 | Personal organisation auto-created at signup | Every user has exactly one org with role `owner` |
| F-003 | API keys: create, list, reveal once, revoke, scopes | Revoked key rejected within 60 seconds; hash only in DB |
| F-004 | `POST /v1/audio/speech` (non-streaming) | OpenAI client works with only a base-URL change |
| F-005 | `GET /v1/models`, `GET /v1/credits`, `GET /v1/voices` | Return only what the caller's plan may use |
| F-006 | Credit ledger with reserve / commit / release | 1,000 synthetic requests incl. 50 forced failures and 20 duplicates reconcile to zero divergence |
| F-007 | Rate limiting per key: RPM, concurrency, characters/minute | 429 with `Retry-After`; limits per plan (section 10.6) |
| F-008 | Two engines live: `boli-flash-1`, `boli-indic-1` | Both selectable; both return audio for Hindi text |
| F-009 | Audio stored in R2, delivered by signed URL | Expired URL returns 403; cross-tenant URL cannot be constructed |
| F-010 | Studio v0: text box, voice picker, generate, play, download, history | Works on mobile Chrome; max 4 engineering days |
| F-011 | Usage chart and balance in dashboard | Matches ledger to the credit |
| F-012 | Checkout: plan subscription and credit top-up | Webhook credits ledger idempotently; replay is a no-op |
| F-013 | Docs site with working `curl` above the fold | New user reaches first audio in under 60 seconds |
| F-014 | Admin console: find org, inspect usage, adjust credits, suspend | Every action audit-logged |
| F-015 | Status page with per-model availability and honest latency | Shows p50 warm and cold-start figures |
| F-016 | Legal pages: terms, privacy, acceptable use, consent policy, abuse form | Abuse form reachable without login |

### 4.2 P1 — production credibility

| ID | Requirement | Acceptance criteria |
|---|---|---|
| F-101 | Voice cloning with consent flow (`POST /v1/voices`) | Returns 202; unusable until reviewed; R10-R12 enforced |
| F-102 | Provenance records and `disclosure` parameter | Every clip has a record; cloned real voices force `audible` |
| F-103 | Celebrity / public-figure blocklist | Blocks on voice name, sample fingerprint and generated text |
| F-104 | Watermark detection endpoint | Returns true for Boli audio generated by a watermarking engine |
| F-105 | Organisations: invite, roles, seats | Roles: owner, admin, member, billing |
| F-106 | Async jobs (`/v1/jobs`), queue, retries, dead-letter | 40-minute chapter completes unattended |
| F-107 | Streaming (`/v1/audio/speech/stream`), chunked + SSE | First audio chunk before full synthesis completes |
| F-108 | Webhooks with HMAC signing and delivery log | Retries with backoff for 24h; replay-safe |
| F-109 | Generated TypeScript and Python SDKs | Published; generated from OpenAPI in CI |
| F-110 | Spend caps and low-balance alerts | `credits.low` at 20% and 5% |
| F-111 | Usage export by key, model, day (CSV) | Totals equal ledger |
| F-112 | Account closure, data export, erasure | Completes within 7 days; logged |
| F-113 | `POST /v1/audio/transcriptions` | OpenAI-compatible; faster-whisper backed |
| F-114 | Abuse pipeline with paging on `due_at` | Timed drill completes in under 3 hours |

### 4.3 P2 — revenue-gated (build F-201 first)

| ID | Requirement | Build when |
|---|---|---|
| F-201 | **Production pipeline:** script upload -> segmentation -> voice assignment -> narration -> SRT/VTT captions -> loudness-normalised stitched master -> provenance manifest | After 10 paying customers |
| F-202 | Per-finished-minute billing as a second metering dimension | With F-201 |
| F-203 | Pronunciation dictionary per org | A customer complains about a name twice |
| F-204 | Multi-speaker dialogue projects | Edtech or podcast customer asks |
| F-205 | Dedicated inference endpoint per enterprise tenant | A customer pays for it |
| F-206 | Data-residency region selection | A signed contract requires it |
| F-207 | Fine-tuned custom voices | Zero-shot proves insufficient for a paying customer |
| F-208 | Hindi/Hinglish fine-tune of Qwen3-TTS (R&D bet) | Month 4+, time-boxed |

---

## 5. Non-functional requirements

| Area | Requirement |
|---|---|
| Latency (warm) | `boli-flash-1`: first byte under 800 ms for 200 characters. `boli-indic-1`: under 2.5 s. Targets are estimates until Milestone 0 |
| Latency (cold) | Published honestly on the status page. Weights baked into images to avoid download at boot |
| Availability | 99.5% monthly for gateway and control API at launch. No SLA promised below Enterprise |
| Correctness | Ledger divergence between `usage_events` and `credit_entries` must be exactly zero; nightly reconciliation alerts on any difference |
| Scalability | Stateless gateway and workers; horizontal scale. Single Postgres primary is sufficient through 10,000 customers |
| Security | RLS on every tenant table; least-privilege DB roles; TLS everywhere; hashed keys; signed URLs; secret scanning |
| Privacy | Data-flow map maintained in `docs/data-flow.md`; retention automated by `delete_after`; erasure and export supported |
| Observability | Structured JSON logs with `request_id`; Sentry; metrics for RTF, queue depth, cold starts, credit burn, 5xx rate |
| Accessibility | Dashboard and Studio meet WCAG 2.1 AA for contrast and keyboard navigation |
| Internationalisation | UTF-8 end to end; Devanagari and mixed-script input tested explicitly |
| Cost | Fixed monthly infra under USD 60 until 25 paying customers (no warm GPU before then) |
| Portability | Any model or GPU provider replaceable without touching the dashboard, billing or SDKs |

---

## 6. Tech stack [DECIDED]

**Version policy:** pin the latest stable release of each dependency at scaffold time and record it in lockfiles. Do not invent version numbers from memory; resolve them with the package manager.

| Layer | Choice | Why this and not the alternative |
|---|---|---|
| Web framework | **Next.js (App Router) + React + TypeScript (strict)** | One codebase for site, dashboard, Studio and docs; server components keep keys server-side |
| UI | **Tailwind CSS + shadcn/ui** | Copy-in components, MIT, no runtime dependency |
| Auth | **Better Auth** (MIT) in the Next.js app | Open source and self-owned; avoids per-MAU cost and an external dependency on the critical path (vs Clerk) |
| Backend language | **Python 3.12+** | Same language as every model runtime; one skill set |
| API framework | **FastAPI + Pydantic v2** | Generates the OpenAPI 3.1 spec that drives SDK generation |
| ORM / migrations | **SQLAlchemy 2 (async) + asyncpg + Alembic** | Mature, explicit transactions for the ledger |
| Database | **PostgreSQL 16+** | Row-level security, strong constraints for idempotent billing |
| Cache / queue | **Valkey (or Redis)** with Streams | Rate limits, key cache, job queue. BSD-licensed Valkey preferred |
| Object storage | **Cloudflare R2** | Zero egress; USD 0.015/GB-month *(verified)* |
| Edge | **Cloudflare** (DNS, WAF, TLS) | Free tier sufficient |
| GPU | **RunPod Serverless**, 24GB class at USD 0.75/hr, 48GB at USD 1.22/hr *(verified)* | Cheapest credible per-second billing with scale-to-zero |
| Worker runtime | **PyTorch + CUDA** base image, one container per model family | Weights baked into the image |
| Payments | **Polar** (merchant of record) for global; **Razorpay** for INR | MoR removes global tax registration; Razorpay gives FIRC for export claims |
| Email | Any transactional provider behind an interface (`packages/email`) | Swappable |
| Errors | **Sentry** | Free tier at start |
| Metrics | **Prometheus + Grafana** (Grafana Cloud free tier) | Standard |
| Logging | **structlog** (Python), JSON to stdout | Request-id correlation |
| Tracing | **OpenTelemetry** | Gateway -> worker span linkage |
| JS tooling | **pnpm + Turborepo**, ESLint, Prettier, Vitest, Playwright | Monorepo standard |
| Python tooling | **uv**, **ruff** (lint+format), **pyright**, **pytest** + pytest-asyncio | Fast, single toolchain |
| Docs | **MDX inside `apps/web`** (e.g. Fumadocs) | No extra vendor; API reference generated from OpenAPI |
| SDKs | Generated from OpenAPI in CI; thin hand-written ergonomic layer | Never hand-maintain two clients |
| CI/CD | **GitHub Actions**; Docker images to GHCR | Free for this scale |
| Hosting (control plane) | Next.js on Vercel or Cloudflare Pages; APIs on a small container host or VM | Keep gateway and control API as separate processes from day one |
| IaC | Plain scripts + RunPod endpoint templates in `infra/` | Terraform only when there is a second environment to keep in sync |

### 6.1 Explicitly rejected

| Rejected | Reason |
|---|---|
| Lago | AGPL-3.0; heavier than a 3-table ledger |
| Forking VoiceStudio / OmniVoice-Studio | AGPL-3.0 desktop app, no multi-tenancy, default weights CC-BY-NC |
| Forking `code-with-antonio/resonance` | No licence |
| Stripe India for cross-border | Invite-only, cards only, roughly 6.3% all-in, no FIRC *(verified via secondary sources)* |
| Celery | Heavier than Redis Streams for this workload |
| Kubernetes | Two stateless services and a serverless GPU pool do not need it |
| MongoDB / second datastore | Billing needs relational constraints |
| Buying GPUs | Converts variable cost to fixed before utilisation is known |
| Cloning the ElevenLabs API surface | Permanently derivative; offer a shim later if asked |

### 6.2 Model registry [DECIDED unless marked]

| Public id | Upstream engine | Weights licence | Languages | Cloning | Role |
|---|---|---|---|---|---|
| `boli-flash-1` | Kokoro-82M | Apache-2.0 | 8 incl. Hindi, English | No | Cheap bulk, free tier |
| `boli-indic-1` | AI4Bharat IndicF5 | MIT | 11 Indic incl. Hindi | Yes (reference + transcript) | Primary Indian-language engine |
| `boli-indic-x-1` | AI4Bharat Indic Parler-TTS | Apache-2.0 | 20 Indic + English | No (caption-steered) | Languages IndicF5 lacks |
| `boli-clone-1` **[OPEN]** | Chatterbox Multilingual | MIT | 23 incl. Hindi | Yes, zero-shot; PerTh watermark | Cloning, if benchmark permits |
| `boli-transcribe-1` | faster-whisper | MIT | 99 | n/a | ASR and caption alignment |
| reserve | Qwen3-TTS (0.6B / 1.7B) | Apache-2.0 | 10, **no Hindi** | Yes | Non-Indian languages; fine-tune target |

IndicF5's terms require cloning only voices for which there is explicit permission. That obligation is implemented by R10.

---

## 7. Architecture

### 7.1 Two planes

| | Control plane | Inference data plane |
|---|---|---|
| Owns | Identity, money, policy, consent, audit | Audio bytes |
| State | Stateful (Postgres) | Stateless |
| Hardware | Cheap CPU | GPU, billed per second |
| Change rate | Slow | Fast (models come and go) |
| Knows tenants | Yes | **No** |
| Services | `apps/web`, `apps/control-api` | `apps/inference-gateway`, `workers/*` |

The gateway sits on the boundary: it authenticates, rate-limits and reserves credits (control concerns, via Redis and a narrow ledger call), then hands a tenant-free job envelope to a worker.

### 7.2 System diagram

```mermaid
flowchart TB
  subgraph client["Clients"]
    DEV["Developer app (SDK / REST)"]
    WEB["Browser: Studio + dashboard"]
  end

  subgraph edge["Cloudflare"]
    CF["WAF, TLS, DNS"]
    R2[("R2 audio bucket")]
  end

  subgraph cp["CONTROL PLANE (CPU, stateful)"]
    NEXT["apps/web (Next.js + Better Auth)"]
    CTRL["apps/control-api (FastAPI)"]
    PG[("PostgreSQL + RLS")]
  end

  subgraph dp["DATA PLANE (GPU, stateless)"]
    GW["apps/inference-gateway (FastAPI)"]
    RD[("Valkey: rate limits, key cache, Streams")]
    W1["worker: flash (Kokoro)"]
    W2["worker: indic (IndicF5)"]
    W3["worker: clone (Chatterbox)"]
    W4["worker: transcribe (faster-whisper)"]
  end

  PAY["Polar / Razorpay"]
  OBS["Sentry + Grafana"]

  DEV --> CF --> GW
  WEB --> CF --> NEXT --> CTRL --> PG
  GW --> RD
  GW -->|"reserve / commit"| CTRL
  GW -->|"/infer envelope"| W1 & W2 & W3 & W4
  W1 & W2 & W3 & W4 -->|"audio"| R2
  GW -->|"signed URL or stream"| CF
  PAY -->|"webhooks"| CTRL
  CTRL -.->|"customer webhooks"| DEV
  cp -.-> OBS
  dp -.-> OBS
```

### 7.3 Synchronous request lifecycle (`POST /v1/audio/speech`)

```mermaid
sequenceDiagram
  participant C as Client
  participant G as Gateway
  participant R as Valkey
  participant L as Control API (ledger)
  participant W as Worker
  participant S as R2

  C->>G: POST /v1/audio/speech (Bearer key, Idempotency-Key)
  G->>R: lookup sha256(key) -> org, plan, scopes (60s cache)
  G->>R: rate-limit check (RPM, concurrency, chars/min)
  G->>G: validate, resolve model + voice, estimate credits
  G->>L: reserve(org, estimate x 1.10, reservation_id)
  alt insufficient
    L-->>G: 402
    G-->>C: 402 insufficient_credits
  end
  G->>W: POST /infer (no tenant identity)
  W-->>G: audio + audio_seconds + compute_ms + model_version
  G->>S: put object (org-prefixed key)
  G->>L: record usage_event, commit(actual), release(remainder), provenance
  G-->>C: 200 audio bytes + X-* headers
  Note over L: sweeper releases reservations older than 15 min
```

### 7.4 Service-to-service authentication

- **Browser -> `apps/web`:** Better Auth session cookie.
- **`apps/web` -> `control-api`:** short-lived (60 s) internal JWT signed with `INTERNAL_JWT_SECRET`, carrying `user_id`, `org_id`, `role`. The control API trusts only this token; it is never exposed to the browser.
- **Client -> gateway:** `Authorization: Bearer boli_live_...` API key.
- **Gateway -> control-api:** service token (`GATEWAY_SERVICE_TOKEN`) restricted to ledger and metering endpoints.
- **Gateway -> worker:** RunPod endpoint API key; payload carries no tenant data.
- **Studio generation:** the browser calls `apps/web`, which calls the gateway with a server-held per-org internal key. The browser never holds an API key.

---

## 8. Repository structure

```
boli/
├─ CLAUDE.md                      # copy of this file (agents auto-load)
├─ AGENTS.md                      # same content, for other IDE agents
├─ LICENSES.md                    # per-model licence audit (code, weights, SHA, date)
├─ README.md
├─ package.json                   # pnpm workspace root
├─ pnpm-workspace.yaml
├─ turbo.json
├─ pyproject.toml                 # uv workspace root
├─ .pre-commit-config.yaml
├─ .github/workflows/
│  ├─ ci.yml                      # lint, typecheck, test, import-lint, licence-audit
│  ├─ workers.yml                 # build + push worker images
│  └─ sdks.yml                    # regenerate SDKs from OpenAPI
│
├─ apps/
│  ├─ web/                        # Next.js: marketing, dashboard, Studio, docs
│  │  ├─ app/
│  │  │  ├─ (marketing)/          # landing, pricing, legal pages
│  │  │  ├─ (auth)/               # sign-in, sign-up, verify
│  │  │  ├─ (dashboard)/          # keys, usage, billing, voices, settings
│  │  │  ├─ studio/               # text -> voice -> generate -> history
│  │  │  ├─ admin/                # separate role; audit-logged
│  │  │  ├─ docs/                 # MDX docs + generated API reference
│  │  │  ├─ report-abuse/         # public, no login
│  │  │  └─ api/                  # route handlers: auth, internal proxy, webhooks-in
│  │  ├─ components/              # shadcn/ui + app components
│  │  ├─ lib/                     # auth, control-api client, internal JWT
│  │  └─ tests/                   # Vitest + Playwright
│  │
│  ├─ control-api/                # FastAPI: orgs, keys, ledger, billing, voices, admin
│  │  ├─ boli_control/
│  │  │  ├─ main.py
│  │  │  ├─ deps.py               # auth deps, db session with app.current_org
│  │  │  ├─ routers/              # orgs, keys, credits, usage, voices, billing, admin, abuse
│  │  │  ├─ services/             # business logic (no FastAPI imports)
│  │  │  ├─ webhooks/             # polar.py, razorpay.py (signature verify, idempotent)
│  │  │  └─ jobs/                 # sweeper, reconciliation, purge, licence-audit
│  │  └─ tests/
│  │
│  └─ inference-gateway/          # FastAPI: public /v1/*
│     ├─ boli_gateway/
│     │  ├─ main.py
│     │  ├─ auth.py               # key hash lookup, scopes
│     │  ├─ ratelimit.py          # sliding window in Valkey
│     │  ├─ router.py             # model registry -> endpoint, fallback chain
│     │  ├─ routes/               # speech, stream, transcriptions, jobs, voices, models, usage
│     │  ├─ providers/            # runpod.py (GPU provider adapter; swappable)
│     │  ├─ storage.py            # R2 put + signed URL
│     │  ├─ queue.py              # Redis Streams producer/consumer
│     │  └─ errors.py             # error envelope (section 10.5)
│     └─ tests/
│
├─ workers/
│  ├─ _contract/                  # /infer schema (Pydantic) + conformance test suite
│  ├─ flash-kokoro/               # Dockerfile, handler.py, weights baked in
│  ├─ indic-indicf5/
│  ├─ clone-chatterbox/
│  └─ transcribe-whisper/
│
├─ packages/
│  ├─ db/                         # SQLAlchemy models, Alembic migrations, RLS policies
│  ├─ billing/                    # ledger: reserve, commit, release, reconcile (pure functions + SQL)
│  ├─ provenance/                 # manifest writer, watermark hooks, disclosure prefix
│  ├─ textnorm/                   # Devanagari/Latin normalisation, numbers, dates, currency
│  ├─ safety/                     # blocklist, abuse heuristics
│  ├─ email/
│  └─ openapi/                    # exported openapi.json (source of truth for SDKs)
│
├─ sdks/
│  ├─ typescript/                 # @boli/sdk (generated + ergonomic layer)
│  └─ python/                     # boli (generated + ergonomic layer)
│
├─ bench/                         # Milestone 0 benchmark: corpus, runners, scoring, results
│  ├─ corpus.jsonl
│  ├─ run.py
│  └─ results/
│
├─ infra/
│  ├─ docker-compose.dev.yml      # postgres, valkey, minio (R2 stand-in), mock worker
│  ├─ runpod/                     # endpoint templates per worker
│  └─ scripts/                    # deploy, rollback, seed
│
└─ docs/
   ├─ data-flow.md                # DPDP data-flow map
   ├─ runbooks/                   # model-down, queue-backed-up, takedown, wrong-charge
   └─ adr/                        # architecture decision records
```

**Boundary rule (R1):** `workers/*` may import only from `workers/_contract`. `apps/inference-gateway` may import `packages/provenance`, `packages/textnorm`, `packages/safety`, `packages/openapi` but **not** `packages/db` models directly for writes outside the ledger client. CI enforces both.

---

## 9. Worker contract (`/infer`) [HARD RULE]

Every worker, for every model, implements exactly this. It is the only coupling between platform and models.

### 9.1 Request

```json
{
  "job_id": "job_01HQ8ZK4M2",
  "capability": "tts",
  "text": "नमस्ते, आज का lesson शुरू करें।",
  "language": "hi",
  "voice_ref": {
    "kind": "preset",
    "id": "indic_f_01",
    "embedding_url": null,
    "reference_text": null
  },
  "params": {
    "sample_rate": 24000,
    "format": "mp3",
    "speed": 1.0,
    "seed": 42
  },
  "stream": false,
  "watermark": true
}
```

- `capability`: `tts` | `asr` | `embed_voice`
- `voice_ref.kind`: `preset` | `embedding` (cloned; `embedding_url` is a short-lived signed R2 URL)
- For `asr`: replace `text` with `audio_url`; response carries `text`, `segments`, `words`.
- For `embed_voice`: `audio_urls[]` in, `embedding_b64` out. The worker must not persist the source audio.

### 9.2 Response

```json
{
  "job_id": "job_01HQ8ZK4M2",
  "audio_b64": "<base64>",
  "audio_seconds": 4.82,
  "compute_ms": 410,
  "model_version": "indicf5@2026-03-11",
  "watermarked": false,
  "word_timings": [{ "word": "नमस्ते", "start": 0.08, "end": 0.41 }]
}
```

When `stream` is true the worker yields ordered chunks `{ "seq": n, "audio_b64": "...", "audio_seconds": 0.52 }` and a final `{ "done": true, ...totals }`.

### 9.3 Errors

```json
{ "error": { "code": "unsupported_language", "message": "...", "retryable": false } }
```

Codes: `unsupported_language`, `text_too_long`, `invalid_voice_ref`, `oom`, `timeout`, `internal`. Only `oom`, `timeout`, `internal` are retryable.

### 9.4 Worker rules

- Stateless. No database, no tenant identifiers, no long-lived credentials.
- Weights baked into the image; no download at boot.
- `GET /healthz` returns model id, version, device and warm status.
- Must pass `workers/_contract` conformance tests before deployment.
- Must report `compute_ms` accurately; it drives margin analysis.
- Long text is chunked at sentence boundaries by the **gateway**, not the worker; workers accept at most the model's safe single-pass length.

---

## 10. Public API specification

Base URL `https://api.boli.ai` *(domain not yet acquired)*. All paths under `/v1`. JSON unless noted. UTF-8.

### 10.1 Design decisions

- OpenAI-compatible on `/v1/audio/speech` and `/v1/audio/transcriptions` only. Clean native resources everywhere else.
- Return raw audio bytes, not base64 JSON, on synchronous speech.
- `Idempotency-Key` header accepted on every `POST`; same key + same body returns the original result, same key + different body returns `409`.
- Path version changes only on breaking changes. Model evolution uses dated ids: `boli-indic-1` (moving alias) and `boli-indic-1-2026-11-30` (immutable).
- Deprecation: 90 days' notice for an alias, 12 months for a dated model, `Sunset` response header.

### 10.2 Endpoints

| Method | Path | Scope | Milestone | Purpose |
|---|---|---|---|---|
| POST | `/v1/audio/speech` | `speech:write` | M2 | Synthesise, non-streaming |
| POST | `/v1/audio/speech/stream` | `speech:write` | M5 | Synthesise, chunked or SSE |
| POST | `/v1/audio/transcriptions` | `transcribe:write` | M5 | ASR |
| POST | `/v1/jobs` | `speech:write` | M5 | Long-form async job |
| GET | `/v1/jobs/{id}` | `speech:write` | M5 | Job state and result |
| POST | `/v1/jobs/{id}/cancel` | `speech:write` | M5 | Cancel |
| GET | `/v1/voices` | `voices:read` | M2 | List voices |
| GET | `/v1/voices/{id}` | `voices:read` | M2 | Voice detail incl. consent status |
| POST | `/v1/voices` | `voices:write` | M4 | Create cloned voice (multipart) -> 202 |
| DELETE | `/v1/voices/{id}` | `voices:write` | M4 | Revoke and purge |
| POST | `/v1/watermark/detect` | `speech:write` | M4 | Detect Boli watermark |
| GET | `/v1/models` | any | M2 | Models, capabilities, languages, multiplier |
| GET | `/v1/usage` | `usage:read` | M3 | Aggregates by period, model, key |
| GET | `/v1/credits` | `usage:read` | M2 | Balance, reserved, resets_at |
| GET | `/v1/health` | none | M2 | Per-model availability and p50 latency |

### 10.3 `POST /v1/audio/speech`

Request:

```json
{
  "model": "boli-indic-1",
  "input": "नमस्ते, आज का weather कैसा है?",
  "voice": "vc_8kQ2mZ",
  "language": "hi-IN",
  "response_format": "mp3",
  "sample_rate": 24000,
  "speed": 1.0,
  "seed": 42,
  "disclosure": "metadata",
  "metadata": { "project": "ch-07" }
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `model` | string | yes | Public model id or dated id |
| `input` | string | yes | Up to the plan's max characters per request |
| `voice` | string | yes | Preset id or `vc_...` |
| `language` | BCP-47 | no | Auto-detected if omitted |
| `response_format` | `mp3` \| `wav` \| `pcm` \| `opus` | no | Default `mp3` |
| `sample_rate` | int | no | 8000-48000; default 24000 |
| `speed` | float | no | 0.5-2.0 |
| `seed` | int | no | Reproducibility where the engine supports it |
| `disclosure` | `metadata` \| `audible` \| `both` | no | Default `metadata`. Forced to include `audible` for cloned real voices (R14) |
| `metadata` | object | no | Echoed in usage and webhooks; max 1 KB |

Response `200`, `Content-Type: audio/mpeg`, body = bytes. Headers:

```
X-Request-Id: req_01HQ8ZK...
X-Model-Version: indicf5@2026-03-11
X-Audio-Seconds: 4.82
X-Characters-Billed: 31
X-Credits-Remaining: 1248193
X-Provenance-Id: prv_01HQ8ZK...
X-RateLimit-Limit / -Remaining / -Reset
```

### 10.4 Other schemas

```json
// POST /v1/voices  (multipart/form-data)
// fields: name, sample[] (1-5 files), consent_artifact, consent_type,
//         owner_name, owner_email, language, visibility
// -> 202
{
  "id": "vc_8kQ2mZ",
  "name": "Priya - warm narration",
  "status": "pending_review",
  "consent": { "status": "recorded", "artifact_sha256": "9f2c...", "recorded_at": "2026-11-30T12:04:11Z" },
  "languages": ["hi", "en"],
  "estimated_ready_at": "2026-11-30T12:06:00Z"
}

// POST /v1/jobs
{
  "type": "long_form_tts",
  "model": "boli-indic-1",
  "voice": "vc_8kQ2mZ",
  "segments": [ { "id": "s1", "text": "..." }, { "id": "s2", "text": "..." } ],
  "output": { "format": "mp3", "stitch": true, "captions": "srt" },
  "webhook_url": "https://app.example.com/hooks/boli"
}
// -> 202
{ "id": "job_01HQ...", "status": "queued", "segments": 2,
  "estimated_credits": 4820, "credits_reserved": 5302 }

// GET /v1/credits
{ "balance": 1248193, "reserved": 5302, "included_monthly": 2000000,
  "resets_at": "2026-12-01T00:00:00Z", "plan": "creator" }
```

Voice status values: `pending_review`, `ready`, `rejected`, `revoked`.
Job status values: `queued`, `running`, `succeeded`, `failed`, `cancelled`, `expired`.

### 10.5 Errors

Envelope (always):

```json
{ "error": {
    "type": "insufficient_credits",
    "code": "credits_below_reservation",
    "message": "Balance 412 is below the 5302 required for this request.",
    "param": null,
    "request_id": "req_01HQ8ZK...",
    "docs_url": "https://docs.boli.ai/errors/insufficient_credits" } }
```

| HTTP | `type` | Retry? |
|---|---|---|
| 400 | `invalid_request_error` | No |
| 401 | `authentication_error` | No |
| 402 | `insufficient_credits` | After top-up |
| 403 | `permission_error` | No |
| 404 | `not_found` | No |
| 409 | `idempotency_conflict` | No |
| 413 | `payload_too_large` | Split input |
| 422 | `unsupported_language` | Choose another model |
| 429 | `rate_limit_exceeded` | After `Retry-After` |
| 451 | `content_blocked` | No; appeal |
| 500 | `api_error` | Backoff |
| 503 | `model_unavailable` | Backoff or fallback |

### 10.6 Plans, limits and pricing

Credits are characters, 1:1.

| Plan | USD/month | Included chars | Effective USD/1M | Overage USD/1M | RPM | Concurrency | Chars/min | Max chars/request | Clone slots | Retention |
|---|---|---|---|---|---|---|---|---|---|---|
| Free | 0 | 20,000 | - | blocked | 10 | 1 | 2,000 | 1,000 | 0 | 24 h |
| Starter | 9 | 500,000 | 18.00 | 12 | 60 | 2 | 20,000 | 5,000 | 1 | 7 d |
| Creator | 29 | 2,000,000 | 14.50 | 10 | 180 | 5 | 80,000 | 20,000 | 3 | 7 d |
| Pro Developer | 99 | 10,000,000 | 9.90 | 8 | 600 | 15 | 400,000 | 50,000 | 10 | 30 d |
| Business | 399 | 60,000,000 | 6.65 | 6 | 1,800 | 40 | 1,500,000 | 100,000 | 30 | 30 d |
| Enterprise | from 2,000 | negotiated | custom | custom | dedicated endpoint | | | | unlimited | configurable |

Production pipeline (P2): **USD 0.40 per finished minute** narration with captions; USD 0.75 multi-speaker; branded voice setup USD 149 one-off plus USD 19/month per slot.

Model credit multipliers are stored in `models.credit_multiplier` (default 1.0; cloning engine higher once measured).

### 10.7 Streaming

- Audio formats: HTTP chunked transfer of raw frames.
- With `Accept: text/event-stream`: SSE events `chunk` (`seq`, `audio_b64`, `audio_seconds`), `timing` (`word`, `start`, `end`), `done` (totals, `provenance_id`), `error`.
- No WebSockets until conversational agents are in scope.

### 10.8 Webhooks

Events: `job.completed`, `job.failed`, `job.cancelled`, `voice.ready`, `voice.rejected`, `voice.revoked`, `credits.low`, `credits.exhausted`, `key.created`, `key.revoked`.

Signature header `X-Boli-Signature: t=<unix>,v1=<hex hmac-sha256(secret, "<t>.<body>")>`. Reject timestamps older than 5 minutes. Retry non-2xx with exponential backoff for 24 hours. Deliveries visible in the dashboard.

### 10.9 SDK usage (target ergonomics)

```ts
import { Boli } from "@boli/sdk";
const boli = new Boli({ apiKey: process.env.BOLI_API_KEY! });

const audio = await boli.speech.create({
  model: "boli-indic-1",
  input: "कल का class 10 बजे शुरू होगा।",
  voice: "preset_meera",
  language: "hi-IN",
});
await audio.writeToFile("lesson-01.mp3");
```

```python
from boli import Boli, InsufficientCredits

boli = Boli()  # reads BOLI_API_KEY
try:
    audio = boli.speech.create(model="boli-indic-1", input=text, voice="preset_meera")
    audio.write_to_file("lesson-01.mp3")
except InsufficientCredits as e:
    print(e.credits_required, e.credits_available)
```

```bash
curl https://api.boli.ai/v1/audio/speech \
  -H "Authorization: Bearer $BOLI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"boli-flash-1","input":"Hello from Boli","voice":"preset_meera"}' \
  --output hello.mp3
```

---

## 11. Data model (PostgreSQL)

Ids are prefixed ULIDs generated in the application (`org_`, `usr_`, `key_`, `ue_`, `vc_`, `job_`, `ast_`, `prv_`, `abr_`). All timestamps `TIMESTAMPTZ`. Better Auth owns its own tables (`user`, `session`, `account`, `verification`); `users` below mirrors identity for foreign keys.

```sql
CREATE EXTENSION IF NOT EXISTS citext;

-- ---------- tenancy ----------
CREATE TABLE organizations (
  id           TEXT PRIMARY KEY,
  name         TEXT NOT NULL,
  slug         CITEXT UNIQUE NOT NULL,
  plan         TEXT NOT NULL DEFAULT 'free',
  country      TEXT,
  data_region  TEXT NOT NULL DEFAULT 'global',
  status       TEXT NOT NULL DEFAULT 'active',   -- active|suspended|closed
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id              TEXT PRIMARY KEY,
  email           CITEXT UNIQUE NOT NULL,
  email_verified  BOOLEAN NOT NULL DEFAULT false,
  name            TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE memberships (
  org_id   TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  user_id  TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role     TEXT NOT NULL,                        -- owner|admin|member|billing
  PRIMARY KEY (org_id, user_id)
);

-- ---------- api keys ----------
CREATE TABLE api_keys (
  id            TEXT PRIMARY KEY,
  org_id        TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  name          TEXT NOT NULL,
  key_hash      BYTEA NOT NULL,                  -- sha256(secret)
  key_prefix    TEXT NOT NULL,                   -- 'boli_live_a1b2' for display
  environment   TEXT NOT NULL DEFAULT 'live',    -- live|test
  scopes        TEXT[] NOT NULL DEFAULT '{}',
  last_used_at  TIMESTAMPTZ,
  revoked_at    TIMESTAMPTZ,
  created_by    TEXT REFERENCES users(id),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX api_keys_hash_uq ON api_keys (key_hash);
CREATE INDEX api_keys_org_active ON api_keys (org_id) WHERE revoked_at IS NULL;

-- ---------- credit ledger (append-only) ----------
CREATE TABLE credit_entries (
  id              BIGSERIAL PRIMARY KEY,
  org_id          TEXT NOT NULL REFERENCES organizations(id),
  kind            TEXT NOT NULL CHECK (kind IN
                    ('grant','purchase','reserve','commit','release','refund','expire','adjust')),
  amount          BIGINT NOT NULL CHECK (amount >= 0),  -- always positive; kind gives the sign
  reservation_id  TEXT,
  usage_event_id  TEXT,
  payment_id      TEXT,
  expires_at      TIMESTAMPTZ,
  note            TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX credit_entries_org_time ON credit_entries (org_id, created_at DESC);
-- one reserve, at most one commit and one release per reservation
CREATE UNIQUE INDEX credit_entries_resv_kind_uq
  ON credit_entries (reservation_id, kind) WHERE reservation_id IS NOT NULL;
-- a payment credits the ledger at most once
CREATE UNIQUE INDEX credit_entries_payment_uq
  ON credit_entries (payment_id) WHERE payment_id IS NOT NULL AND kind = 'purchase';

-- ---------- usage ----------
CREATE TABLE usage_events (
  id               TEXT PRIMARY KEY,
  org_id           TEXT NOT NULL REFERENCES organizations(id),
  api_key_id       TEXT REFERENCES api_keys(id),
  idempotency_key  TEXT,
  capability       TEXT NOT NULL,                -- tts|asr|clone|production
  model_id         TEXT NOT NULL,
  model_version    TEXT NOT NULL,
  voice_id         TEXT,
  characters       INTEGER NOT NULL DEFAULT 0,
  audio_seconds    NUMERIC(10,3) NOT NULL DEFAULT 0,
  compute_ms       INTEGER,
  credits_charged  BIGINT NOT NULL,
  gpu_class        TEXT,
  worker_region    TEXT,
  request_id       TEXT NOT NULL,
  provenance_id    TEXT,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX usage_events_idem_uq
  ON usage_events (org_id, idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX usage_events_org_time ON usage_events (org_id, created_at DESC);

-- ---------- models / voices / consent ----------
CREATE TABLE models (
  id                  TEXT PRIMARY KEY,          -- boli-indic-1
  version             TEXT NOT NULL,             -- indicf5@2026-03-11
  capability          TEXT NOT NULL,             -- tts|asr|clone
  engine              TEXT NOT NULL,
  endpoint_url        TEXT NOT NULL,
  gpu_class           TEXT NOT NULL,
  languages           TEXT[] NOT NULL,
  supports_cloning    BOOLEAN NOT NULL DEFAULT false,
  supports_streaming  BOOLEAN NOT NULL DEFAULT false,
  credit_multiplier   NUMERIC(6,3) NOT NULL DEFAULT 1.0,
  weights_license     TEXT NOT NULL,             -- audited; CI-gated (R17)
  license_audited_at  DATE NOT NULL,
  min_plan            TEXT NOT NULL DEFAULT 'free',
  status              TEXT NOT NULL DEFAULT 'ga',-- ga|preview|deprecated|retired
  sunset_at           TIMESTAMPTZ
);

CREATE TABLE voices (
  id             TEXT PRIMARY KEY,
  org_id         TEXT REFERENCES organizations(id) ON DELETE CASCADE,  -- NULL = preset
  name           TEXT NOT NULL,
  kind           TEXT NOT NULL,                  -- preset|cloned|designed
  engine         TEXT NOT NULL,
  languages      TEXT[] NOT NULL,
  embedding_uri  TEXT,                           -- R2 key; never raw audio
  is_real_person BOOLEAN NOT NULL DEFAULT false, -- drives R14
  visibility     TEXT NOT NULL DEFAULT 'private',
  status         TEXT NOT NULL DEFAULT 'pending_review',
  revoked_at     TIMESTAMPTZ,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE voice_consents (
  id                    TEXT PRIMARY KEY,
  voice_id              TEXT NOT NULL REFERENCES voices(id) ON DELETE CASCADE,
  subject_name          TEXT NOT NULL,
  subject_email         TEXT,
  subject_is_requester  BOOLEAN NOT NULL,
  consent_type          TEXT NOT NULL,           -- spoken_statement|written_signed|license_agreement
  artifact_uri          TEXT NOT NULL,
  artifact_sha256       BYTEA NOT NULL,
  scope                 TEXT NOT NULL,
  territory             TEXT,
  expires_at            TIMESTAMPTZ,
  verified_by           TEXT REFERENCES users(id),
  verified_at           TIMESTAMPTZ,
  revoked_at            TIMESTAMPTZ,
  revocation_reason     TEXT,
  created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX voice_consents_active ON voice_consents (voice_id) WHERE revoked_at IS NULL;

-- R10 in the database: a cloned voice cannot become 'ready' without verified, unrevoked consent
CREATE FUNCTION enforce_voice_consent() RETURNS trigger AS $$
BEGIN
  IF NEW.kind = 'cloned' AND NEW.status = 'ready' AND NOT EXISTS (
       SELECT 1 FROM voice_consents c
       WHERE c.voice_id = NEW.id AND c.revoked_at IS NULL AND c.verified_at IS NOT NULL
         AND (c.expires_at IS NULL OR c.expires_at > now())) THEN
    RAISE EXCEPTION 'cloned voice % cannot be ready without verified consent', NEW.id;
  END IF;
  RETURN NEW;
END $$ LANGUAGE plpgsql;
CREATE TRIGGER voices_consent_gate BEFORE INSERT OR UPDATE ON voices
  FOR EACH ROW EXECUTE FUNCTION enforce_voice_consent();

-- ---------- jobs / assets / provenance ----------
CREATE TABLE jobs (
  id              TEXT PRIMARY KEY,
  org_id          TEXT NOT NULL REFERENCES organizations(id),
  api_key_id      TEXT REFERENCES api_keys(id),
  type            TEXT NOT NULL,                 -- speech|long_form_tts|transcription|clone|production
  status          TEXT NOT NULL DEFAULT 'queued',
  model_id        TEXT REFERENCES models(id),
  voice_id        TEXT REFERENCES voices(id),
  reservation_id  TEXT,
  segments_total  INTEGER NOT NULL DEFAULT 1,
  segments_done   INTEGER NOT NULL DEFAULT 0,
  attempts        SMALLINT NOT NULL DEFAULT 0,
  error_code      TEXT,
  webhook_url     TEXT,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  finished_at     TIMESTAMPTZ
);
CREATE INDEX jobs_org_time ON jobs (org_id, created_at DESC);
CREATE INDEX jobs_active ON jobs (status) WHERE status IN ('queued','running');

CREATE TABLE audio_assets (
  id             TEXT PRIMARY KEY,
  org_id         TEXT NOT NULL REFERENCES organizations(id),
  job_id         TEXT REFERENCES jobs(id) ON DELETE SET NULL,
  r2_key         TEXT NOT NULL,                  -- '<org_id>/<yyyy>/<mm>/<asset_id>.<ext>'
  format         TEXT NOT NULL,
  bytes          BIGINT NOT NULL,
  audio_seconds  NUMERIC(10,3) NOT NULL,
  provenance_id  TEXT,
  delete_after   TIMESTAMPTZ NOT NULL,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX audio_assets_purge ON audio_assets (delete_after);

CREATE TABLE provenance_records (
  id             TEXT PRIMARY KEY,
  org_id         TEXT NOT NULL,
  asset_id       TEXT REFERENCES audio_assets(id) ON DELETE SET NULL,
  model_id       TEXT NOT NULL,
  model_version  TEXT NOT NULL,
  voice_id       TEXT,
  consent_id     TEXT REFERENCES voice_consents(id),
  disclosure     TEXT NOT NULL,                  -- metadata|audible|both
  watermarked    BOOLEAN NOT NULL DEFAULT false,
  manifest_uri   TEXT,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- billing / webhooks / abuse / audit ----------
CREATE TABLE subscriptions (
  id                  TEXT PRIMARY KEY,
  org_id              TEXT NOT NULL REFERENCES organizations(id),
  provider            TEXT NOT NULL,             -- polar|razorpay
  provider_sub_id     TEXT NOT NULL,
  plan                TEXT NOT NULL,
  status              TEXT NOT NULL,             -- active|past_due|cancelled
  current_period_end  TIMESTAMPTZ,
  UNIQUE (provider, provider_sub_id)
);

CREATE TABLE payment_events (                    -- raw inbound webhooks, for replay safety
  provider     TEXT NOT NULL,
  event_id     TEXT NOT NULL,
  payload      JSONB NOT NULL,
  processed_at TIMESTAMPTZ,
  received_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (provider, event_id)
);

CREATE TABLE webhook_endpoints (
  id          TEXT PRIMARY KEY,
  org_id      TEXT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  url         TEXT NOT NULL,
  secret_enc  BYTEA NOT NULL,
  events      TEXT[] NOT NULL,
  disabled_at TIMESTAMPTZ
);

CREATE TABLE webhook_deliveries (
  id            BIGSERIAL PRIMARY KEY,
  endpoint_id   TEXT NOT NULL REFERENCES webhook_endpoints(id) ON DELETE CASCADE,
  event_type    TEXT NOT NULL,
  payload       JSONB NOT NULL,
  attempt       SMALLINT NOT NULL DEFAULT 0,
  status_code   INTEGER,
  next_retry_at TIMESTAMPTZ,
  delivered_at  TIMESTAMPTZ,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE abuse_reports (
  id             TEXT PRIMARY KEY,
  reporter_email TEXT,
  asset_id       TEXT,
  provenance_id  TEXT,
  voice_id       TEXT,
  category       TEXT NOT NULL,                  -- impersonation|nonconsensual|fraud|legal_order|other
  details        TEXT,
  status         TEXT NOT NULL DEFAULT 'open',
  due_at         TIMESTAMPTZ NOT NULL,
  resolved_at    TIMESTAMPTZ,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX abuse_reports_due ON abuse_reports (status, due_at);

CREATE TABLE audit_log (
  id          BIGSERIAL PRIMARY KEY,
  org_id      TEXT,
  actor_type  TEXT NOT NULL,                     -- user|api_key|system|admin
  actor_id    TEXT,
  action      TEXT NOT NULL,
  target      TEXT,
  ip          INET,
  metadata    JSONB NOT NULL DEFAULT '{}',
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX audit_log_org_time ON audit_log (org_id, created_at DESC);
```

### 11.1 Row-level security (apply to every table with `org_id`)

```sql
ALTER TABLE usage_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_events FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON usage_events
  USING (org_id = current_setting('app.current_org', true))
  WITH CHECK (org_id = current_setting('app.current_org', true));
```

Roles: `boli_app` (NOBYPASSRLS; used by control API request handlers and gateway), `boli_admin` (BYPASSRLS; admin console and background jobs only, every use audit-logged), `boli_migrate` (owner; migrations only). Each request opens a transaction and runs `SET LOCAL app.current_org = '<org_id>'`.

### 11.2 Balance definition

```
available = SUM(grant, purchase, refund, adjust  where not expired)
          - SUM(commit)
          - SUM(reserve whose reservation_id has no commit and no release)
```

Implement as a SQL function `credit_available(org_id)`. Never cache it in a column (R5). A Redis hint may be used for fast rejection, but the reserve transaction always re-checks in Postgres under `pg_advisory_xact_lock(hashtext(org_id))`.

---

## 12. Billing and metering logic [HARD RULE]

1. **Estimate.** `credits = ceil(len(input_chars) * models.credit_multiplier)`. Reserve `ceil(estimate * 1.10)`.
2. **Reserve.** One transaction: advisory lock on org, check `credit_available >= reserve`, insert `reserve`. Otherwise `402`.
3. **Run.** Call the worker. On retryable error retry up to 2 times with the same `reservation_id`.
4. **Settle.** One transaction: insert `usage_events`, insert `commit` (actual), insert `release` (reserve minus actual, if positive).
5. **Fail.** On terminal failure insert `release` for the full reserve. No `usage_event`.
6. **Sweep.** Every minute: release reservations older than 15 minutes with no resolution; mark their jobs `expired`.
7. **Reconcile.** Nightly: per org per day, `SUM(usage_events.credits_charged)` must equal `SUM(commit)`. Any difference pages a human.
8. **Grants.** Monthly plan allowance is a `grant` with `expires_at` at period end (no rollover). Top-ups are `purchase` with no expiry. Consume expiring credits first.
9. **Payments.** Insert the raw webhook into `payment_events` first (primary key gives replay safety), verify the signature, then write the `purchase` entry keyed by `payment_id`.
10. **Finished-minute billing (P2).** Same ledger; `capability = 'production'`, credits derived from `audio_seconds` using a per-minute credit rate.

---

## 13. Security, safety and compliance requirements

Not legal advice. An Indian technology lawyer must review before launch.

### 13.1 Regulatory facts driving the design *(verified 2026-11-30 via law-firm analyses; official text to be read by counsel)*

| Regime | Fact | Product consequence |
|---|---|---|
| India IT (Intermediary Guidelines) Amendment Rules, 2026 | In force 20 Feb 2026. Covers "synthetically generated information"; voice synthesis and cloning tools named. Audio needs a prominently prefixed disclosure; permanent provenance metadata with a unique identifier where technically feasible; labels must not be removable | `disclosure` parameter, `provenance_records`, watermarking |
| Same | Takedown: 3 h (court/government order), 2 h (non-consensual intimate/morphed), 36 h (unlawful-content grievance), 7 d (general) | `abuse_reports.due_at`, paging, runbook |
| Same | Non-compliance removes safe harbour under IT Act s.79(1) | Compliance is P1, not optional |
| Same | Whether a pure B2B API is a covered intermediary is **unresolved** | Build for compliance regardless |
| India DPDP Act + Rules 2025 | Rules notified Nov 2025; operative obligations (notice, consent, security, breach, retention) from **13 May 2027**; penalties up to INR 250 crore | Data-flow map, retention automation, erasure/export, breach playbook |
| Indian personality-rights case law | Courts have injuncted AI voice platforms as named defendants (e.g. Arijit Singh v. Codible Ventures, Bombay HC 2024; further orders through Feb 2026) | R10, R11, blocklist, revocation, review queue |
| EU AI Act Article 50 | Transparency obligations applicable from 2 Aug 2026; deepfake labelling applies without intent to deceive | Same provenance + disclosure machinery; adopt the voluntary Code of Practice |
| FEMA / GST | Export receipts must route via an Authorised Dealer bank; eFIRC needed for zero-rated export claims | MoR for global, Razorpay for INR |

### 13.2 Security controls checklist

- [ ] RLS enabled and forced on every tenant table; test proves cross-tenant read returns zero rows
- [ ] API key secrets never logged; log only `key_prefix`
- [ ] Input size limits enforced at the gateway before any model call
- [ ] Uploaded audio validated (type, duration 5-120 s, size under 20 MB) and virus-scanned
- [ ] R2 keys prefixed by `org_id`; signed URLs default 1 hour
- [ ] Webhook URLs validated against SSRF (no private IP ranges, no redirects to them)
- [ ] Admin routes require a distinct role and re-authentication
- [ ] Rate limits on auth endpoints and the public abuse form
- [ ] Dependency and container scanning in CI
- [ ] Backups daily with point-in-time recovery; restore tested monthly
- [ ] Secrets only in the host secret store; rotation documented

### 13.3 Abuse and impersonation controls (P1)

- Blocklist of public figures (film, music, sport, politics) applied to voice names, uploaded sample fingerprints and generated text targeting a named person.
- Cloning limited by plan; anomaly alerts on sudden volume or on text patterns typical of fraud (OTP, bank, urgent-payment scripts).
- KYC step before raising cloning limits.
- Revocation purges the embedding and disables the voice immediately; derived assets flagged.
- Public, login-free abuse form; every report gets a `due_at` and pages on approach.

### 13.4 Retention

| Data | Retention |
|---|---|
| Generated audio | 24 h (Free), 7 d (Starter/Creator), 30 d (Pro/Business), configurable (Enterprise) |
| Cloning source audio | Deleted within 24 h of embedding extraction (R12) |
| Voice embeddings | Until voice revoked or account closed |
| Consent artefacts | Life of the voice plus the legally advised limitation period |
| Usage events, ledger, audit log | Retained for accounting; personal fields minimised |
| Provenance records | Retained after asset deletion (they are the evidence) |

---

## 14. Unit economics (inputs for pricing code and dashboards)

Formula: `cost per audio-hour = RTF x GPU_USD_per_hour / utilisation`; `cost per 1M chars = cost per audio-hour x 18.52` at the **assumed** 900 characters per minute (54,000 per audio-hour). Re-measure characters per minute on Devanagari/Hinglish text in Milestone 0.

| Engine | RTF | Source | USD/1M chars at 100% util | at 40% util |
|---|---|---|---|---|
| Kokoro-82M | ~0.03 | third-party benchmark | 0.42 | 1.04 |
| IndicF5 (F5 arch, PyTorch) | ~0.147 | F5-TTS repo figure | 2.04 | 5.10 |
| IndicF5 with TensorRT | ~0.040 | F5-TTS repo figure | 0.56 | 1.39 |
| Chatterbox Multilingual (unoptimised) | ~1.0 | single third-party test on A10G | 13.89 | **34.72** |
| Qwen3-TTS 0.6B | unknown | must test | - | - |

GPU rate used: USD 0.75/hr (RunPod Serverless 24GB, *verified*). Storage and delivery on R2 is about USD 0.015 per 1M characters, i.e. negligible. A warm A40 pod costs USD 0.59/hr, about USD 431/month; do not add it before roughly 25 paying customers.

**Consequence for engineering:** the cloning engine may cost more than competitors charge. Do not expose per-character cloning pricing until Milestone 0 measures it; `models.credit_multiplier` must be configurable without a deploy.

---

## 15. Configuration (environment variables)

| Variable | Used by | Purpose |
|---|---|---|
| `DATABASE_URL` | control-api, gateway | Postgres as `boli_app` |
| `DATABASE_ADMIN_URL` | control-api jobs, admin | Postgres as `boli_admin` |
| `DATABASE_MIGRATE_URL` | migrations | Postgres as `boli_migrate` |
| `VALKEY_URL` | gateway, control-api | Rate limits, cache, Streams |
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` | gateway, control-api | Object storage |
| `R2_SIGNED_URL_TTL_SECONDS` | gateway | Default 3600 |
| `RUNPOD_API_KEY` | gateway | GPU provider |
| `RUNPOD_ENDPOINT_FLASH`, `_INDIC`, `_CLONE`, `_TRANSCRIBE` | seed script | Populates `models.endpoint_url` |
| `INTERNAL_JWT_SECRET` | web, control-api | web -> control-api tokens |
| `GATEWAY_SERVICE_TOKEN` | gateway, control-api | gateway -> ledger |
| `BETTER_AUTH_SECRET`, `BETTER_AUTH_URL` | web | Sessions |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | web | OAuth |
| `POLAR_ACCESS_TOKEN`, `POLAR_WEBHOOK_SECRET` | control-api | Global billing |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | control-api | INR billing |
| `EMAIL_PROVIDER_API_KEY`, `EMAIL_FROM` | control-api | Transactional email |
| `SENTRY_DSN` | all | Errors |
| `ABUSE_PAGER_WEBHOOK` | control-api | Pages a human on `due_at` |
| `APP_ENV` | all | `dev` \| `staging` \| `prod` |
| `PUBLIC_API_BASE_URL`, `PUBLIC_APP_URL` | web, docs | URLs |

Ship `.env.example` with every variable and no real values. Validate all configuration at startup with Pydantic Settings / zod and fail fast.

---

## 16. Local development

```bash
# prerequisites: Docker, Node (LTS), pnpm, Python 3.12+, uv
pnpm install
uv sync
docker compose -f infra/docker-compose.dev.yml up -d   # postgres, valkey, minio, mock-worker
uv run alembic -c packages/db/alembic.ini upgrade head
uv run python infra/scripts/seed.py                     # plans, models, preset voices, demo org
pnpm dev                                                # web :3000, control-api :8001, gateway :8000
```

- `mock-worker` implements `/infer` and returns a short sine-wave clip with realistic `audio_seconds`, so the whole platform runs without a GPU. All non-benchmark tests use it.
- MinIO stands in for R2 locally (S3-compatible).
- `make bench` runs the Milestone 0 benchmark against real GPU pods (costs money; never in CI).

Common commands: `pnpm lint`, `pnpm typecheck`, `pnpm test`, `uv run ruff check`, `uv run ruff format`, `uv run pyright`, `uv run pytest`, `pnpm e2e`.

---

## 17. Testing strategy and CI gates

| Layer | Tooling | Must cover |
|---|---|---|
| Unit | pytest, Vitest | Ledger maths, rate limiter, text normalisation, signature verification, error envelope |
| Property | Hypothesis | Ledger: for any interleaving of reserve/commit/release/retry, balance never negative and never double-charged |
| Integration | pytest + real Postgres + Valkey (containers) | RLS isolation, reserve-under-concurrency, webhook replay, sweeper |
| Contract | `workers/_contract` suite | Every worker image, plus the mock worker |
| End-to-end | Playwright | Sign up -> key -> generate -> hit limit -> pay -> generate |
| Compliance | pytest | Consent bypass attempt fails (R10); cloned real voice forces audible disclosure (R14); every clip has provenance (R13) |
| Load | k6 or Locust (staging only) | 1,000 requests with 50 forced failures and 20 duplicates reconcile to zero |

**CI must fail on:** lint or type errors; any failing test; import-lint violation (R1); a `models` seed row without audited licence (R17); detected secret; OpenAPI drift (spec changed but `packages/openapi/openapi.json` or SDKs not regenerated); migration without a downgrade.

---

## 18. Coding conventions

- **Python:** ruff for lint and format; pyright strict on `packages/billing` and `packages/db`; async everywhere in services; no business logic in routers (routers call `services/`); no raw SQL outside `packages/db` and `packages/billing`; explicit transactions for anything touching money.
- **TypeScript:** `strict: true`; no `any`; server components by default; client components only when interactive; all control-API calls through one typed client in `apps/web/lib`.
- **Errors:** raise typed domain errors; one handler maps them to the section 10.5 envelope. Never leak stack traces or upstream model names.
- **Logging:** structured JSON; always include `request_id`; never log input text, audio, API secrets or consent artefacts. Log character counts instead.
- **Ids:** prefixed ULIDs; never expose serial integers publicly.
- **Migrations:** one Alembic revision per change, with downgrade; RLS policy added in the same revision as any new tenant table.
- **Commits / PRs:** conventional commits; each PR states which requirement ids (F-xxx) and rules (Rxx) it touches.
- **Docs:** every public endpoint change updates OpenAPI, the MDX reference and both SDKs in the same PR.
- **Comments:** explain why, not what. Mark unresolved items `TODO(open-question): <section 22 id>`.
- **Dependencies:** adding one requires checking its licence; no AGPL/GPL in linked code (R19).

---

## 19. Build plan (milestones)

Build in this order. Each milestone lists agent-sized tasks and acceptance criteria. Do not start a milestone until the previous one passes.

### M0 — Benchmark gate (days 1-7). No platform code.

**Goal:** replace every *estimate* in this document with a measurement.

Tasks:
1. `bench/corpus.jsonl`: 500 sentences (150 Hindi, 150 Hinglish, 100 Indian-English, 100 English; include proper nouns, digits/currency/dates, acronyms).
2. One runner per engine: Kokoro-82M, IndicF5, Indic Parler-TTS, Chatterbox Multilingual, Qwen3-TTS-0.6B. Pin commits and checkpoint SHAs.
3. Scoring: character error rate via Whisper large-v3; speaker similarity via ECAPA (cloning engines); warm RTF; time to first audio; peak VRAM (median of 50 runs after 3 warm-ups).
4. Measure characters per minute of generated Devanagari/Hinglish speech.
5. Cost calculator: RTF x pod rate / utilisation -> USD per 1M characters.
6. Write `bench/results/REPORT.md` and `LICENSES.md`.

Acceptance: `make bench` reproduces a table for all five engines; written decision on the engine behind `boli-flash-1`, `boli-indic-1`, `boli-clone-1`; section 14 updated with measured values. Budget: USD 15-30.

Decision this gate exists for: **is Chatterbox Multilingual economically viable for Hindi cloning?** If RTF is near 1.0 and cannot be improved: restrict cloning to a per-voice priced product, or defer cloning.

### M1 — Foundations (days 8-12)

Tasks: monorepo scaffold (pnpm + Turborepo + uv); `infra/docker-compose.dev.yml`; `packages/db` models + first Alembic revision incl. RLS and roles; `workers/_contract` schema + conformance tests + mock worker; CI workflow with all section 17 gates; `.env.example`; config validation; error envelope; request-id middleware; Sentry.

Acceptance: `pnpm dev` boots all three services against local containers; CI green; a test proves cross-tenant read returns zero rows; import-lint blocks a deliberate `workers -> packages/db` import.

### M2 — Core API and ledger (days 13-20)

Tasks: Better Auth sign-up/sign-in/verify; org auto-creation; API key service (create, hash, reveal once, revoke, scopes) + Valkey cache; `packages/billing` (reserve/commit/release, advisory lock, sweeper, reconciliation job); rate limiter; model registry + router + RunPod provider adapter; `flash-kokoro` and `indic-indicf5` worker images deployed to RunPod Serverless; R2 storage + signed URLs + lifecycle; `POST /v1/audio/speech`, `GET /v1/models`, `/v1/voices`, `/v1/credits`, `/v1/health`; seed preset voices.

Acceptance: `curl` example returns Hindi audio from both engines in production; property tests on the ledger pass; 1,000-request load test with 50 forced failures and 20 duplicates reconciles to zero; revoked key rejected within 60 s; exhausted credits return 402.

### M3 — Dashboard, Studio, payments, docs (days 21-30) -> **P0 complete**

Tasks: dashboard (keys, balance, usage chart, plan); Studio v0 (max 4 days); Polar checkout for subscriptions and top-ups; Razorpay for INR; webhook handlers via `payment_events`; plan grants with expiry; admin console; docs site with quickstart and generated reference; status page; legal pages and public abuse form; `GET /v1/usage`.

Acceptance: a stranger signs up, creates a key, generates audio, hits the free limit, pays, and generates again with no manual intervention; a replayed payment webhook does not double-credit; one internal property runs its audio through Boli; pre-launch checklist (section 19.1) passes.

### M4 — Consent, cloning, provenance (days 31-45)

Tasks: `packages/provenance` (manifest writer, audible disclosure prefix, watermark hooks); `disclosure` parameter and R14 enforcement; `clone` worker with `embed_voice`; `POST /v1/voices` multipart flow -> embedding -> source deletion within 24 h -> consent hashing -> review queue in admin -> `voice.ready`; DB trigger for R10; blocklist; `DELETE /v1/voices/{id}` revocation and purge; `/v1/watermark/detect`; abuse pipeline with paging and the takedown runbook.

Acceptance: automated test proves a clone cannot reach `ready` without verified consent; every clip has a provenance row; timed takedown drill under 3 hours; source audio provably deleted and audit-logged.

*Skip this milestone entirely if open question Q2 resolves to "no cloning at launch"; keep provenance, disclosure and the abuse pipeline, which are required regardless.*

### M5 — Async, streaming, SDKs, organisations (days 46-60) -> **P1 complete**

Tasks: Redis Streams job queue, retries, dead-letter; `/v1/jobs` with sentence-boundary chunking and stitching; SSE + chunked streaming; outbound webhooks with HMAC and delivery log; `transcribe-whisper` worker and `/v1/audio/transcriptions`; OpenAPI export and generated `@boli/sdk` and `boli` packages; organisations, invites, roles; spend caps and `credits.low`; CSV usage export; account closure, export and erasure.

Acceptance: a 40-minute chapter completes unattended and survives a worker failure mid-job; both SDKs published and used by the docs examples; 10 paying customers; public benchmark published.

### M6 — Production pipeline (days 61-90)

Tasks: project model (script, segments, voice map, renders); script ingestion (txt, docx, pasted text); segmentation and optional speaker detection; narration via `/v1/jobs`; captions (SRT/VTT) from word timings or whisper alignment; loudness normalisation and stitching with ffmpeg; delivery page with downloads and provenance manifest; per-finished-minute metering; pronunciation dictionary; one dedicated endpoint for a design partner.

Acceptance: a 20-page lesson script becomes chaptered MP3s with SRT captions and a provenance manifest, unattended, in under 15 minutes; first invoice billed per finished minute.

### 19.1 Pre-launch checklist (blocks M3 sign-off)

1. No secrets in git; scanning active.
2. RLS test green as `boli_app`.
3. Ledger load test reconciles to zero; no orphaned reservations after sweep.
4. Key revocation effective within 60 s and audit-logged.
5. Expired signed URL returns 403; no bucket listing; no cross-tenant URL.
6. 429 vs 402 behave as specified.
7. Cold-start p50/p99 measured after 15 minutes idle and published.
8. One real INR and one real USD payment end to end, then refunded.
9. Database restored from backup to a scratch instance.
10. Alerts wired: queue depth, 5xx rate, ledger divergence, worker failures, abuse `due_at`.
11. Legal pages live; grievance contact published; abuse form reachable without login.
12. Test abuse report pages a human; runbook walked once, timed.
13. Tagged release and a one-command rollback, exercised.

---

## 20. Rules for coding agents

**MUST**
- Read sections 3, 9 and 12 before touching `packages/billing`, `packages/db`, `workers/` or anything involving voices.
- Keep changes scoped to the current milestone and the requirement ids named in the task.
- Write or update tests in the same change; run lint, typecheck and tests before declaring done.
- Use the mock worker for all automated tests.
- Update OpenAPI, docs and SDKs together when a public endpoint changes.
- State assumptions explicitly and surface conflicts with this document instead of silently resolving them.
- Prefer the simplest implementation that satisfies the acceptance criteria.

**MUST NOT**
- Add a dependency, model or service not listed in section 6 without flagging it and checking its licence.
- Introduce a mutable balance column, a second datastore, or billing logic outside `packages/billing`.
- Import database code into workers, or pass tenant identity to workers.
- Make cloning synchronous, optional-consent, or reviewable-later.
- Log input text, audio, secrets or consent artefacts.
- Expose upstream model names in public ids, responses or errors.
- Invent prices, limits, benchmarks or legal claims. Use this document; if it is silent, ask.
- Polish the Studio beyond F-010. It is an on-ramp, not the product.
- Build anything in section 21.

**Review by a human, line by line:** ledger transaction boundaries, RLS policies, the consent trigger, the `/infer` contract, payment webhook handlers.

---

## 21. Do not build yet

| Item | Why not | Build when |
|---|---|---|
| Voice marketplace | Two-sided liquidity cannot be bootstrapped; large legal surface | 200+ paying customers and 20 artists asking |
| Own foundation model | Out of reach for a bootstrapped team | Not planned |
| Real-time conversational agents | Different product and competitors; needs VAD, turn-taking, telephony | A customer pays; then use Pipecat or LiveKit |
| Speech-to-speech | Highest impersonation risk, narrow demand | Not in year one |
| Video dubbing | Long quality cycles; translation model licensing | Month 6+, as a pipeline extension |
| Sound-effect generation | Unrelated market; available models are non-commercial | No trigger |
| Audiobook product | A publishing business, not infrastructure | Only if customers pull |
| White-label API | Thin margin; attribution constraints | An agency commits to a minimum |
| Lago or any billing platform | AGPL; unnecessary | USD 50k+ MRR with complex plans |
| Multi-region / data residency | Real cost before any requirement | A signed contract requires it |
| Kubernetes | Solves no current problem | Team of five or more |
| Warm GPU worker | Latency purchase, not capacity | About 25 paying customers or p95 complaints |

---

## 22. Open questions

| ID | Question | Default until answered | Affects |
|---|---|---|---|
| Q1 | Commercial wedge: finished-minute production vs pure developer API | Production wedge with API on-ramp | Sections 1, 4.3, 10.6, M6 |
| Q2 | Is voice cloning in scope at launch? | No in P0; P1 behind the consent gate | F-101..104, M4 |
| Q3 | Cloning engine | Chatterbox Multilingual if M0 shows acceptable RTF | Section 6.2, pricing |
| Q4 | Trademark, domain, npm/PyPI/GitHub availability for "Boli" | Unverified; fallback name "Svara" | Package names, domains |
| Q5 | Is a pure B2B API a covered intermediary under the 2026 IT Rules? | Assume yes | Section 13 |
| Q6 | Characters per minute for Devanagari/Hinglish | 900 (assumption) | Section 14, all cost figures |
| Q7 | Merchant of record choice (Polar vs Dodo Payments) | Polar | F-012 |
| Q8 | Control-plane host | Small container host or VM; Vercel/Pages for web | Deployment |
| Q9 | Does RunPod offer an India region suitable for residency claims? | Do not promise residency | F-206 |

---

## 23. Success metrics

| Horizon | Metric | Target |
|---|---|---|
| Day 30 | P0 live; internal property on platform; first external payment | Yes |
| Day 60 | Paying customers | 10 |
| Day 60 | Customer feedback calls logged | 30 |
| Day 90 | Monthly recurring revenue | USD 1,500+ |
| Day 90 | Enterprise design partner | 1 signed or in paper |
| Always | Ledger divergence | 0 |
| Always | Takedown drill | Under 3 hours |
| Always | Gross margin on inference | Above 65% |

**Kill or pivot criteria (day 90):** fewer than 5 customers pay anything; Hinglish output is not clearly competitive at the price; or an incumbent ships per-finished-minute production pricing.

---

## 24. Glossary

| Term | Meaning |
|---|---|
| Control plane | Stateful services owning identity, money, policy |
| Data plane | Stateless GPU path that turns a job into audio |
| RTF | Real-time factor: seconds of compute per second of audio (lower is faster) |
| Reservation | Credits held before a job runs, settled by commit and/or release |
| SGI | Synthetically generated information (India IT Rules 2026) |
| Provenance record | Per-clip record of model, voice, consent, disclosure and watermark |
| MoR | Merchant of record: the payment provider is the legal seller and handles tax |
| FIRC / eFIRC | Foreign inward remittance certificate, needed for export-of-services claims |
| RLS | PostgreSQL row-level security |
| Hinglish | Hindi-English code-mixed speech, often mixed-script |
| Finished minute | One minute of delivered, stitched, captioned audio |

---

## 25. References

Research basis for this document: *Boli: AI Voice Infrastructure — Research Report & Build Blueprint* (2026-11-30), which carries the full source list. Key primary sources:

- RunPod pricing — https://www.runpod.io/pricing
- Cloudflare R2 pricing — https://developers.cloudflare.com/r2/pricing
- ElevenLabs API pricing — https://elevenlabs.io/pricing/api
- Sarvam pricing — https://docs.sarvam.ai/api/pricing
- Kokoro-82M — https://huggingface.co/hexgrad/Kokoro-82M
- IndicF5 — https://huggingface.co/ai4bharat/IndicF5
- Indic Parler-TTS — https://huggingface.co/ai4bharat/indic-parler-tts
- Qwen3-TTS — https://github.com/QwenLM/Qwen3-TTS
- Chatterbox — https://github.com/resemble-ai/chatterbox
- OpenAI-compatible worker reference (Apache-2.0) — https://github.com/second-state/qwen3_audio_api
- F5-TTS (code MIT, base weights CC-BY-NC-4.0) — https://github.com/SWivid/F5-TTS
- India IT Rules 2026 overview — https://nhimg.org/india-it-rules-2026-synthetically-generated-information-guide
- DPDP Rules notification (PIB) — https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf
- EU AI Act Article 50 — https://artificialintelligenceact.eu/transparency-rules-article-50/

*End of document.*
