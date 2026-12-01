# Model licence audit

Only models whose **weights** are Apache-2.0 or MIT may be deployed (spec rule R17). This file records what each public model runs on.

| Public id | Engine | Code licence | Weights licence | Weights source | Audited | Status |
|---|---|---|---|---|---|---|
| `boli-flash-1` | Kokoro-82M | Apache-2.0 ([hexgrad/kokoro](https://github.com/hexgrad/kokoro)) | Apache-2.0 | [hexgrad/Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) | 2026-12-01 | Live |
| `boli-transcribe-1` | faster-whisper, Whisper large-v3-turbo (CTranslate2 int8) | MIT ([SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper)) | MIT | [mobiuslabsgmbh/faster-whisper-large-v3-turbo](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo) | 2026-12-01 | Live |
| `boli-indic-1` | AI4Bharat IndicF5 | MIT | MIT, gated; terms require explicit permission for any cloned voice | [ai4bharat/IndicF5](https://huggingface.co/ai4bharat/IndicF5) | 2026-11-30 | Planned |

**Open item:** the Kokoro worker depends on `misaki` (MIT), which loads the `espeak-ng` shared library (GPL-3.0) through `espeakng-loader` for phonemisation. That library runs inside the worker container, not in the platform code, but rule R19 needs a legal review of it before any commercial launch. Replacing it with a non-GPL G2P for Hindi is tracked as a TODO.

## Never deploy

Fish Speech / OpenAudio (CC-BY-NC-SA), Fish Audio S2-pro, F5-TTS base weights (CC-BY-NC-4.0), Dhee-Indic-F5 (CC-BY-NC-4.0), NLLB-200, AudioLDM 2. See spec rule R18.
