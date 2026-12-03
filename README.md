<div align="center">

# बोली · Boli

**Voice APIs that speak Hinglish, and keep the paperwork.**

Open-source text-to-speech and speech-to-text for Hindi, Hinglish and English.
OpenAI-compatible endpoints, open-weight models, and a provenance record on every clip.

[Live demo](https://boli.campusloop.space) · [API docs](https://boli.campusloop.space/docs) · [Spec](docs/PRD.md) · [Contributing](CONTRIBUTING.md)

[![CI](https://github.com/playlikemen/Boli/actions/workflows/ci.yml/badge.svg)](https://github.com/playlikemen/Boli/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

</div>

---

## Why Boli

Teams publishing Hindi and Hinglish audio choose between hiring voice artists, paying premium global APIs that stumble on code-mixed speech, or running open models themselves with no billing, tenancy or compliance layer. Boli is that missing layer, built around open models you can host on one machine.

- **Speaks the way India talks.** `नमस्ते, आज का lesson शुरू करें।` is one sentence, not two languages.
- **Drop-in for OpenAI clients.** `/v1/audio/speech` and `/v1/audio/transcriptions` match the OpenAI shapes. Change the base URL, keep your code.
- **Open weights only.** Every model in production is Apache-2.0 or MIT. No non-commercial weights, no AGPL code.
- **Paperwork built in.** Every clip gets a provenance record and a disclosure mode. Cloned voices cannot go live without verified consent; the database refuses it. Built for India's 2026 IT Rules on synthetic media.
- **Honest billing.** An append-only credit ledger with reserve, commit and release. Out of credits is a `402`, never a surprise bill.
- **Expressive by tag.** `[excited]`, `[whispers]`, `[laughs]`, `[sighs]`, `[pause 1s]`, `[voice:arjun]` inline in the text.
- **Reads numbers like a Hindi speaker.** `₹1,250` becomes एक हज़ार दो सौ पचास रुपये, `10:30 बजे` becomes साढ़े दस बजे.
- **An MCP server too.** Claude, Cursor, Codex and other agents can speak and transcribe with your API key.
- **No GPU required.** The default models run on CPU. A laptop is enough to try it.

## Quickstart (hosted demo)

1. [Create an account](https://boli.campusloop.space/sign-up). The free plan has 20,000 characters and needs no card.
2. Create a key under **Dashboard → API keys**.
3. Call it:

```bash
curl https://boli.campusloop.space/v1/audio/speech \
  -H "Authorization: Bearer $BOLI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"boli-flash-1","input":"कल का class 10 बजे शुरू होगा।","voice":"preset_meera"}' \
  --output class.mp3
```

With the OpenAI SDK you already use:

```python
from openai import OpenAI

boli = OpenAI(base_url="https://boli.campusloop.space/v1", api_key="boli_live_...")
boli.audio.speech.create(model="boli-flash-1", voice="preset_meera", input="नमस्ते, आज का lesson शुरू करें।").write_to_file(
    "hello.mp3"
)

text = boli.audio.transcriptions.create(model="boli-transcribe-1", file=open("lecture.m4a", "rb"))
print(text.text)
```

Transcriptions also return `srt`, `vtt` and `verbose_json` (segments and word timings).

### Expression tags

Direct delivery inline. A delivery tag lasts until the next one or `[normal]`; reactions and pauses go where you put them.

```text
नमस्ते! [excited] आज का result आ गया है! [laughs] [pause 1s] [whispers] किसी को मत बताना। [normal] [voice:arjun] अरे वाह, बधाई हो!
```

| Kind | Tags |
|---|---|
| Delivery | `[excited]` `[happy]` `[whispers]` `[sad]` `[angry]` `[shouts]` `[calm]` `[serious]` `[nervous]` `[slow]` `[fast]` `[normal]` |
| Reactions | `[laughs]` `[chuckles]` `[giggles]` `[sighs]` `[gasps]` `[hmm]` `[clears throat]` `[um]` `[wow]` `[oh]` `[aww]` |
| Timing | `[short pause]` `[pause]` `[long pause]` `[pause 2s]` `[pause 500ms]` |
| Speakers | `[voice:meera]` `[voice:arjun]` ... any preset |

On `boli-expressive-1` tags set the model's own emotional intensity, and reactions are spoken as part of the next sentence. `boli-flash-1` has no emotion control, so the gateway shapes each tagged phrase's pace, pitch and loudness instead. Reactions are spoken interjections, not recordings. The full list is at `GET /v1/expressions`.

### Hindi numbers

Hindi and Hinglish input is normalised before synthesis: Indian-system numbers (lakh, crore), `₹` with paise, `%`, decimals, clock times (सवा, साढ़े, पौने, डेढ़, ढाई) and digit-by-digit phone numbers. Send `"text_normalization": "off"` to skip it.

### MCP

```bash
claude mcp add --transport http boli https://boli.campusloop.space/mcp \
  --header "Authorization: Bearer $BOLI_API_KEY"
```

Tools: `text_to_speech` (returns audio, supports tags), `transcribe_audio` (public URL or base64), `list_voices`, `list_expression_tags`, `get_credits`. Same billing and limits as the REST API. Clients that cannot set `Authorization` can send `x-api-key`.

## Self-host in three commands

Needs Docker with Compose v2 and about 8 GB of free disk for model weights. No GPU.

```bash
git clone https://github.com/playlikemen/Boli && cd Boli
./infra/scripts/init-env.sh     # writes infra/.env with random secrets
./infra/scripts/deploy.sh       # builds images, migrates, seeds, starts everything
```

The first build downloads the model weights into the worker images, so it takes a while. Then:

| What | Where |
|---|---|
| Web app, dashboard, playground | http://localhost:4910 |
| Public API (`/v1/*`) | http://localhost:4911 |
| OpenAPI spec | http://localhost:4911/v1/openapi.json |

Sign up at http://localhost:4910/sign-up, create a key, and point any OpenAI client at `http://localhost:4911/v1`.

To serve it publicly, put both ports behind one hostname (route `/v1/*` to the API, everything else to the web app) and set `PUBLIC_APP_URL` in `infra/.env`. [`infra/cloudflared/boli.yml.example`](infra/cloudflared/boli.yml.example) does this with a Cloudflare Tunnel.

Operator commands:

```bash
cd infra
docker compose exec gateway python -m boli_gateway.admin create-org --name "Acme" --plan starter --grant 500000
docker compose exec gateway python -m boli_gateway.admin create-key --org org_...
docker compose exec gateway python -m boli_gateway.admin revoke-key --key key_...
```

## Models

Public ids never expose the engine underneath, so engines can be swapped without breaking clients.

| Boli model | Does | Engine | Weights licence | Runs on |
|---|---|---|---|---|
| `boli-expressive-1` | Natural, emotional text to speech, Hindi + English + 21 languages, watermarked | [Chatterbox Multilingual](https://huggingface.co/ResembleAI/chatterbox) | MIT | CPU (slow), GPU recommended |
| `boli-global-1` | Natural text to speech in 10 world languages (no Hindi) | [Qwen3-TTS 0.6B CustomVoice](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice) | Apache-2.0 | CPU (slow), GPU recommended |
| `boli-lite-1` | Tiny, fast English text to speech | [Kitten TTS nano 0.8](https://huggingface.co/KittenML/kitten-tts-nano-0.8-fp32) | Apache-2.0 | CPU |
| `boli-flash-1` | Fast text to speech, Hindi + English, 6 voices | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | Apache-2.0 | CPU |
| `boli-transcribe-1` | Speech to text, 99 languages, word timings | [Whisper large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo) via faster-whisper | MIT | CPU (int8) |
| `boli-indic-1` | TTS for 11 Indian languages, voice cloning | [IndicF5](https://huggingface.co/ai4bharat/IndicF5) | MIT | GPU, planned |

IndicF5 weights are gated on Hugging Face. To enable `boli-indic-1`, accept the terms with your account and set `ENDPOINT_INDIC` to a worker URL. Per-model licence notes live in [LICENSES.md](LICENSES.md).

## API at a glance

| Method | Path | Purpose |
|---|---|---|
| POST | `/v1/audio/speech` | Synthesise speech, returns audio bytes |
| POST | `/v1/audio/transcriptions` | Transcribe audio (json, text, verbose_json, srt, vtt) |
| GET | `/v1/models` | Models your plan can use |
| GET | `/v1/voices` | Preset and cloned voices |
| GET | `/v1/credits` | Balance, reserved credits, plan |
| GET | `/v1/expressions` | Supported expression tags (no auth) |
| GET | `/v1/health` | Per-model availability (no auth) |
| POST | `/mcp` | MCP server (Streamable HTTP) |

Speech responses carry `X-Characters-Billed`, `X-Credits-Remaining`, `X-Audio-Seconds` and `X-Provenance-Id`. Every error uses one envelope with a `request_id`. Send `Idempotency-Key` on any `POST` to make retries safe.

## Architecture

```
            ┌──────────── control plane (stateful) ───────────┐
browser ──▶ │ apps/web (Next.js, Better Auth) ─▶ apps/control-api │──▶ PostgreSQL (RLS)
            └─────────────────────────────────────────────────┘
client  ──▶ apps/inference-gateway ── auth, rate limit, reserve credits ──▶ ledger
                     │  tenant-free /infer envelope
                     ▼
            ┌──────── data plane (stateless) ────────┐
            │ workers/flash-kokoro  workers/transcribe-whisper │
            └────────────────────────────────────────┘
```

- **Workers know nothing about tenants.** They take a `/infer` request and return audio. Any model that implements the [worker contract](workers/_contract) can be plugged in.
- **Row-level security on every tenant table.** The API connects with a role that cannot bypass it.
- **Balance is never a column.** It is always summed from the append-only `credit_entries` table.

The full design, hard rules and roadmap are in [docs/PRD.md](docs/PRD.md).

## Repository layout

```
apps/web                 Next.js site, auth, dashboard, playground, docs
apps/control-api         FastAPI: orgs, keys, usage, ledger views (internal)
apps/inference-gateway   FastAPI: public /v1 API, rate limits, billing, storage
workers/_contract        /infer request and response schema
workers/flash-kokoro     Kokoro-82M TTS worker (fast)
workers/expressive-chatterbox  Chatterbox Multilingual TTS worker (natural)
workers/global-qwen3     Qwen3-TTS worker (world languages)
workers/lite-kitten      Kitten TTS worker (tiny English)
workers/transcribe-whisper  faster-whisper STT worker
workers/mock             sine-wave worker for tests, no model needed
packages/db              SQL migrations, RLS policies, roles
packages/billing         reserve, commit, release, balance
packages/textnorm        Hindi number, currency and time normalisation
infra                    docker compose, deploy and migrate scripts
docs/PRD.md              product spec and engineering rules
```

## Roadmap

- [x] OpenAI-compatible TTS and STT on open models
- [x] Accounts, organisations, API keys, credit ledger, provenance records
- [x] Dashboard with usage, keys and a TTS/STT playground
- [x] Expression tags, multi-voice scripts, Hindi number normalisation
- [x] MCP server
- [ ] Checkout (Polar, Razorpay) and plan grants
- [ ] IndicF5 worker for 11 Indian languages on GPU
- [ ] Voice cloning behind a consent and human-review gate
- [ ] Streaming, async long-form jobs, webhooks
- [ ] Generated TypeScript and Python SDKs

## Contributing

Issues and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), and read the hard rules in [docs/PRD.md](docs/PRD.md) section 3 before touching billing, the database or workers. Good first areas: text normalisation for numbers and dates in Devanagari, new worker engines, and docs.

Report security issues privately as described in [SECURITY.md](SECURITY.md).

## Responsible use

Boli generates synthetic speech. Do not use it to impersonate real people, defraud anyone, or produce content without consent. Generated clips carry provenance records so they can be traced. Hosted instances must follow the takedown duties in the [spec](docs/PRD.md#13-security-safety-and-compliance-requirements).

## License

Code is [MIT](LICENSE). Model weights keep their own licences, listed in [LICENSES.md](LICENSES.md).
