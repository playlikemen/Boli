# Claude prompt: independently research and plan Naad

Act as a technical co-founder, AI/ML research engineer, GPU-inference architect, SaaS business strategist, financial analyst, licensing researcher, and go-to-market lead.

Your task is to independently research and design a commercially viable AI voice infrastructure SaaS. Do not start coding until the research, architecture, licence review, benchmark plan, unit economics, and launch strategy are complete.

## Product vision

Build **Naad**, a developer-first voice-AI platform with:

- Public APIs for text-to-speech, streaming speech, speech recognition, and long-form jobs.
- A creator-facing Voice Studio for narration and finished audio workflows.
- Multiple interchangeable inference models behind one API.
- Consent-based voice cloning and custom voice profiles.
- A voice library and, later, a marketplace for properly licensed voice talent.
- API keys, usage metering, prepaid credits, subscriptions, analytics, and enterprise plans.
- Later capabilities such as dubbing, speech-to-speech, real-time agents, and white-label/private deployments.

The business should own its product, API, customer relationships, billing logic, voice catalogue, and eventually proprietary voices/models. Use existing models and managed GPU infrastructure initially where commercially permitted.

Assume a bootstrapped technical founder based in India, selling to Indian and global customers. Optimise for a low-cost MVP without compromising customer isolation, payment correctness, voice-owner consent, or security.

## Mandatory independent research

Do not merely repeat the supplied research report. Challenge it. Re-check every important claim using primary sources and current evidence. Inspect GitHub source code, READMEs, commits/releases, licence files, model cards, weights, training-data terms, provider pricing pages, and applicable legal texts.

For each claim, distinguish:
- Verified facts.
- Estimates.
- Assumptions.
- Recommendations.
- Unresolved questions.

Cite sources and record the date checked. Do not invent stars, prices, throughput, latency, licence permissions, domain availability, or legal requirements. If a claimed feature or repository cannot be verified, say so.

## Workstream 1: Market and positioning

Benchmark ElevenLabs, Cartesia, Deepgram, PlayHT, Fish Audio, Resemble AI, OpenAI, Google, Azure, Sarvam AI, Gnani, Reverie, Navana, and other relevant competitors.

Compare official pricing, languages, quality claims, APIs, cloning, latency, enterprise features, and target customers. Decide whether Naad should be a generic TTS API or focus on a narrower wedge such as compliance-aware Hinglish/Indic audio production, edtech, creators, dubbing, or finished audio workflows. Identify the first customer segment and explain the evidence.

## Workstream 2: Existing GitHub projects and starter SaaS

Find complete or partial projects that could be forked or combined. Inspect actual source code, not only marketing pages. Start with these leads, but search beyond them:

- https://github.com/second-state/qwen3_audio_api
- https://github.com/QwenLM/Qwen3-TTS
- https://github.com/Rahul9214/EchoForge
- https://github.com/code-with-antonio/resonance
- https://github.com/FluidDynamicsAI/OmniVoice-Studio
- https://github.com/getlago/lago

Find better alternatives. Compare frontend, backend, auth, tenancy, API keys, inference, metering, credits, billing, storage, deployment, security, maintenance, code licence, weight licence, and what must be rebuilt.

Give a decisive recommendation: fork, combine, or build a clean SaaS around reusable inference workers. Flag missing or ambiguous licences as blockers.

## Workstream 3: Models and licence audit

Evaluate current TTS, voice-cloning, ASR, and real-time speech options. Include at least Qwen3-TTS, Kokoro, Chatterbox, IndicF5, Indic Parler-TTS, CosyVoice, F5-TTS, Fish Speech/OpenAudio, Piper, faster-whisper, Qwen3-ASR, and newly released alternatives.

For every candidate, verify code licence, weight licence, training-data conditions, commercial hosting rights, language coverage, Hindi/Hinglish support, cloning method, streaming, VRAM, latency, throughput, quality evidence, and maintenance. Treat code, weights, datasets, and voice-owner rights separately.

Recommend primary engines for each use case, but do not make model selection final until benchmarking is complete.

## Workstream 4: Reproducible benchmark

Design a frozen corpus covering Hindi, Hinglish, Indian English, and general English, including proper nouns, numerals, currency, dates, and acronyms. Specify pinned checkpoints, hardware, batch sizes, warm/cold runs, CER/WER, speaker similarity, naturalness evaluation, first-audio latency, real-time factor, peak VRAM, and cost per million characters.

Include human blind listening tests, native-speaker preference scoring, measurable acceptance thresholds, and a reproducible harness. Recommend whether this benchmark should be published.

## Workstream 5: GPU hosting and unit economics

Compare RunPod Serverless and Pods, Modal, Replicate, fal.ai, Baseten, Hugging Face Inference Endpoints, and alternatives. Verify current GPU rates, billing granularity, cold starts, model caching, autoscaling, preemption, storage, bandwidth, region availability, and reliability.

Calculate actual cost per generated minute and per million characters from measured throughput, GPU price, utilisation, queueing, warm capacity, cold starts, audio storage, egress, retries, and observability. Provide MVP, small production, and scaled architectures. Explain when serverless should be replaced by reserved GPUs. Do not recommend buying GPUs before utilisation is demonstrated.

## Workstream 6: SaaS architecture

Design a multi-tenant platform and explicitly separate:

- **Control plane:** users, organisations, roles, API keys, plans, credits, usage, consent, audit logs, billing, model registry, and admin.
- **Inference data plane:** stateless workers, routing, queues, GPU orchestration, streaming, and audio outputs.

Evaluate Next.js, FastAPI, PostgreSQL, Redis/Valkey, Better Auth, Cloudflare R2/S3, CDN, payment providers, observability, and deployment options. Select a minimal coherent stack.

Specify tenant isolation, API-key hashing and scopes, rate limits, idempotency, credit reservation/commit/release, worker isolation, retry behaviour, dead-letter queues, signed temporary URLs, retention, webhook signatures, model versions, and monitoring.

Provide a Mermaid architecture diagram and a practical monorepo layout.

## Workstream 7: API and SDK design

Design REST endpoints for speech, streaming speech, transcription, long-form jobs, voices, model catalogue, usage, credits, and health. Use OpenAI compatibility where it reduces adoption friction, but define clean native resources for platform-specific functionality.

Provide request/response schemas, audio transport, error model, rate-limit headers, 402 versus 429 semantics, idempotency, webhooks, versioning, and TypeScript/Python examples. Include an OpenAPI-first SDK strategy.

## Workstream 8: Database and billing

Produce a PostgreSQL schema for users, organisations, memberships, API keys, plans, credit ledger, credit reservations, usage events, invoices/payment events, models, voices, consent artefacts, jobs, audio assets, provenance, abuse reports, and audit logs.

Explain transaction boundaries and failure recovery. Billing must be idempotent and reconcile actual usage against ledger entries. Never store API secrets in plaintext.

Compare payment/merchant-of-record options appropriate for an India-based company, including Razorpay, Cashfree, Stripe availability, Polar, Dodo Payments, and alternatives. Verify current onboarding, payout, tax, and eligibility rules.

## Workstream 9: Pricing and business model

Consider raw API usage, creator subscriptions, finished-minute workflows, custom voice setup/licensed usage, marketplace revenue share, enterprise dedicated endpoints, private deployments, SLAs, and white-label infrastructure.

Build Free, Starter, Creator, Pro Developer, Business, and Enterprise tiers only where unit economics support them. Calculate scenarios for 100, 1,000, and 10,000 paying customers, including MRR, GPU spend, storage, payment fees, support, gross margin, operating costs, and break-even. Clearly label assumptions; do not present hypothetical revenue as a forecast.

## Workstream 10: Legal, trust, and abuse prevention

Research applicable Indian laws and rules, EU obligations where relevant, privacy/data-protection rules, voice/identity rights, platform obligations, and payment/tax considerations. Use current primary legal sources. Separate mandatory law from recommended controls and avoid unsupported legal conclusions.

Design explicit voice-owner consent, evidence retention, revocation, deletion, abuse reporting, impersonation detection, provenance metadata/watermarking, human review, incident response, and appeals. Do not permit cloning without documented authority.

## Workstream 11: Branding and go-to-market

Evaluate Naad and propose alternatives. Check domains, company/product conflicts, GitHub organisation names, social handles, and trademark databases. Do not claim clearance without authoritative verification.

Define positioning, first ICP, first ten customers, first hundred customers, free credits, demos, documentation, SDKs, open-source strategy, developer communities, partnerships, and content-led growth.

## Required final deliverables

Produce a decision-grade report with:

1. Executive summary and go/no-go recommendation.
2. Positioning and initial customer segment.
3. Existing repository audit and fork/build verdict.
4. Model matrix with separate code/weight/dataset licence audit.
5. Benchmark specification and acceptance thresholds.
6. GPU-provider comparison and unit economics.
7. Architecture, Mermaid diagram, and monorepo layout.
8. API specification and SDK plan.
9. Database schema and billing transaction design.
10. Pricing tiers and 100/1,000/10,000-customer scenarios.
11. Legal, consent, privacy, and abuse controls.
12. Brand/name recommendations.
13. Go-to-market strategy.
14. P0/P1/P2 scope and 30/60/90-day roadmap.
15. Risks, assumptions, kill criteria, and unanswered questions.

Finish with one concrete recommendation: the exact first model(s), GPU provider, worker contract, control-plane stack, payment approach, pricing metric, first use case, and what should deliberately NOT be built in the MVP.

Do not start implementation until the research gates are met. Avoid a sprawling architecture and avoid building a general-purpose competitor before validating a narrow workflow with paying customers.
