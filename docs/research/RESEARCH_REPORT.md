# Naad: AI Voice Infrastructure — Research Summary

**Research snapshot:** 30 November 2026  
**Source:** Research report supplied for this repository  
**Status:** Preliminary. Re-verify current claims before implementation.

> This summary is a navigation and decision aid. The [full supplied source report](2026-11-30-research-report-source.txt) is preserved separately and should be treated as a dated research input, not as verified truth.

## Executive recommendation

The source report advises against launching as a generic, lowest-price ElevenLabs alternative. Its proposed wedge is a compliance-aware Hinglish and Indic audio-production workflow for edtech and creators, with a developer API as an adoption path. The product would sell finished audio workflows as well as raw inference, rather than relying exclusively on per-character pricing.

## Decisions proposed by the source report

| Area | Proposed direction |
|---|---|
| Product positioning | Compliance-aware Hinglish and Indic audio production, not a generic cheapest-TTS API |
| Initial models | Kokoro-82M for bulk English; IndicF5 for Indic coverage; Chatterbox Multilingual for consent-based cloning |
| Models to avoid pending separate rights | Fish Speech / OpenAudio, F5-TTS base weights, and Dhee-Indic-F5 as described in the source |
| GPU infrastructure | Start with rented RunPod Serverless GPUs and scale to zero; add warm capacity only when latency data justifies it |
| Billing | Merchant-of-record payment provider plus an application-owned, idempotent credit ledger |
| Pricing | Per finished minute for workflow products; per character for raw API usage |
| SaaS architecture | Own the control plane; keep model-specific inference workers stateless and replaceable |
| Naming | Use Naad as a working repository name; validate alternative names and trademarks separately |

These are research recommendations, not validated production decisions. Model licences, model quality, current prices, legal requirements, provider region availability, and unit economics must be rechecked.

## Critical product thesis

The source report argues that raw synthesis is becoming commoditised. It identifies three possible differentiators:

1. **Legal and operational trust:** documented consent, traceability, revocation, retention controls, provenance, and a credible abuse-response process.
2. **Finished output:** scripts turned into narration, captions, and mixed audio rather than selling only generated characters.
3. **Workflow ownership:** a repeatable audio-production pipeline creates more product value than a standalone `/v1/audio/speech` endpoint.

The proposed first customer segment is edtech and creators who need reliable Hinglish and Indic narration.

## Model shortlist proposed by the source

| Use case | Candidate | Validation needed |
|---|---|---|
| Low-cost bulk English | Kokoro-82M | Voice quality, throughput, current serving cost |
| Indic speech | IndicF5 | Language-by-language quality and permitted cloning workflow |
| Consent-based cloning | Chatterbox Multilingual | Speaker similarity, latency, watermark behaviour, licence audit |
| Alternative Indic voices | Indic Parler-TTS | Coverage, quality, latency, and attribution obligations |
| ASR | faster-whisper; evaluate Qwen3-ASR | CER/WER, timestamps, multilingual and code-mixed accuracy |
| Future streaming | Qwen3-TTS streaming variants | Language fit, first-audio latency, deployment maturity |

The source report specifically flags model and weight licence differences. Audit source code, model weights, training datasets, and hosted-service rights independently before using any model commercially.

## Benchmark gate

Before writing the SaaS control plane, run a frozen evaluation corpus containing:

- 150 Hindi utterances
- 150 Hinglish / code-mixed utterances
- 100 Indian-English utterances
- 100 general-English utterances

Include proper nouns, dates, numbers, currency, and acronyms. Pin model revisions and hardware. Measure:

1. Character error rate using an independent ASR pass.
2. Speaker similarity for cloning candidates.
3. Warm real-time factor and time to first audio.
4. Peak VRAM and batch-size behaviour.
5. Cost per million characters from measured throughput and actual GPU rates.
6. Blind preference tests with native speakers.

Do not publish model superiority or price claims from unmeasured estimates.

## Platform architecture

The source report recommends separating two planes:

- **Control plane:** identity, organisations, memberships, API keys, quotas, consent records, billing, usage ledger, model registry, audit logs, and administration.
- **Inference data plane:** stateless model workers, queues, GPU orchestration, routing, streaming, and audio output.

Workers should receive a signed job envelope and return audio plus timing and compute metadata. They should not have direct access to tenant databases or payment data. A stable worker contract makes models and GPU providers replaceable.

## Commercial model

Potential revenue streams include:

- Raw developer API usage, priced per character or generated-audio duration.
- Creator/Voice Studio subscriptions.
- Per-finished-minute narration and dubbing workflows.
- Custom voice setup and recurring licensed usage.
- Voice marketplace revenue share.
- Enterprise dedicated endpoints, private deployment, SLAs, and support.

The source report recommends per-finished-minute pricing for workflow products and a per-character API as an adoption path. Validate gross margins using actual throughput, warm-worker utilisation, cold starts, storage, egress, payment fees, retries, and support costs.

## Safety, privacy, and rights

Voice cloning should require documented authorisation from the voice owner. The product should include consent records, verification, revocation, retention/deletion controls, provenance, abuse reporting, and audit logs. Model code licences, weight licences, training-data rights, voice-owner rights, and hosted API rights are separate questions.

The source report discusses Indian and EU synthetic-media rules. Check the current primary legal texts and obtain qualified legal review before relying on any legal interpretation or promising compliance.

## Source completeness

The supplied source document ends during the database-design section at **Retention**. It references later legal/compliance and roadmap sections that were not present in the uploaded text. The full supplied content is retained verbatim in the source file.
