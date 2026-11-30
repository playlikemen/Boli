# Naad

**Developer-first voice AI and audio-production infrastructure.**

Naad is exploring a platform that combines speech generation, consent-based voice cloning, speech recognition, and finished audio workflows behind a developer API and creator-facing studio.

> Research status: discovery and validation. This repository currently contains research and planning documentation, not a production-ready inference service.

## Strategic thesis

The research direction is **not** to compete as another generic, lowest-price ElevenLabs clone. The proposed initial wedge is a compliance-aware Hinglish and Indic audio-production workflow for education and creators, with a developer API as an adoption path.

## Documentation

- [Documentation index](docs/README.md)
- [Research summary and recommendations](docs/research/RESEARCH_REPORT.md)
- [Full source research report](docs/research/2026-11-30-research-report-source.txt)
- [Independent Claude research prompt](docs/research/CLAUDE_RESEARCH_PROMPT.md)

## Validation before implementation

Benchmark candidate engines on a frozen corpus containing Hindi, Hinglish, Indian English, and general English. Measure intelligibility, naturalness, speaker similarity where applicable, time-to-first-audio, real-time factor, peak VRAM, and fully loaded cost. Do not turn model or provider estimates into pricing promises until the benchmark is complete.

## Important cautions

- Research findings are a dated snapshot, not legal, tax, investment, or licensing advice.
- Verify each model's code licence, weight licence, training-data terms, and hosted-service restrictions separately.
- Do not offer voice cloning without documented permission from the person whose voice is being cloned.
- Do not promise regulatory compliance, data residency, or enterprise certifications until independently verified and implemented.

## Project status

| Area | Status |
|---|---|
| Market and competitor research | Initial research documented |
| Model and licence selection | Shortlist proposed; independent review required |
| Benchmark corpus and harness | Not yet implemented |
| Inference workers | Not yet implemented |
| SaaS control plane | Not yet implemented |
| Billing and credit ledger | Not yet implemented |
| Voice consent and provenance | Design research only |

## Working name

The repository is named **Naad**. Naming and trademark clearance remain open. No domain or trademark availability is claimed.
