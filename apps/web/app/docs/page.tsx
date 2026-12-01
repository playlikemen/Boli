import type { Metadata } from "next";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { API_BASE, VOICES } from "@/lib/site";

export const metadata: Metadata = { title: "Docs - Boli" };

const ERRORS: [number, string, string][] = [
  [400, "invalid_request_error", "Fix the request; do not retry"],
  [401, "authentication_error", "Missing, malformed or revoked key"],
  [402, "insufficient_credits", "Top up, then retry"],
  [403, "permission_error", "Key lacks scope or voice not owned"],
  [404, "not_found", "Unknown resource"],
  [409, "idempotency_conflict", "Idempotency-Key already used"],
  [413, "payload_too_large", "Split the input"],
  [422, "unsupported_language", "Choose another model"],
  [429, "rate_limit_exceeded", "Retry after Retry-After"],
  [451, "content_blocked", "Matched abuse policy; appeal"],
  [500, "api_error", "Retry with backoff"],
  [503, "model_unavailable", "Retry with backoff"],
];

function Code({ children }: { children: string }) {
  return <pre className="overflow-x-auto rounded-xl bg-ink p-5 font-mono text-[0.82rem] leading-relaxed text-paper/90">{children}</pre>;
}

const TOC = [
  ["quickstart", "Quickstart"],
  ["speech", "Text to speech"],
  ["voices", "Voices"],
  ["transcription", "Speech to text"],
  ["endpoints", "Endpoints"],
  ["errors", "Errors"],
];

export default function Docs() {
  return (
    <>
      <SiteHeader signedIn={false} />
      <div className="mx-auto grid max-w-6xl gap-12 px-6 pb-24 pt-6 lg:grid-cols-[12rem_1fr]">
        <nav aria-label="On this page" className="hidden lg:block">
          <ul className="sticky top-8 space-y-2 text-sm">
            {TOC.map(([id, label]) => (
              <li key={id}><a href={`#${id}`} className="text-muted hover:text-ink">{label}</a></li>
            ))}
          </ul>
        </nav>
        <article className="max-w-[72ch] space-y-6 leading-relaxed [&_h2]:mt-14 [&_h2]:scroll-mt-8 [&_h2]:font-display [&_h2]:text-[1.9rem] [&_h2]:leading-tight">
          <h1 id="quickstart" className="text-[2.25rem] font-semibold tracking-[-0.02em]">Quickstart</h1>
          <ol className="list-decimal space-y-2 pl-5">
            <li><a href="/sign-up" className="font-medium underline">Create an account</a>. Free plan, 20,000 characters, no card.</li>
            <li>Open <a href="/dashboard/keys" className="font-medium underline">API keys</a> and create one. It is shown once.</li>
            <li>Export it as <code className="font-mono text-[0.85rem]">BOLI_API_KEY</code> and run the request below.</li>
          </ol>
          <p className="text-muted">
            Base URL <code className="font-mono text-[0.85rem] text-ink">{API_BASE}/v1</code>. Authenticate with{" "}
            <code className="font-mono text-[0.85rem] text-ink">Authorization: Bearer boli_live_...</code>
          </p>

          <h2 id="speech">Text to speech</h2>
          <Code>{`curl ${API_BASE}/v1/audio/speech \\
  -H "Authorization: Bearer $BOLI_API_KEY" \\
  -H "Content-Type: application/json" \\
  -H "Idempotency-Key: lesson-01" \\
  -d '{"model":"boli-flash-1","input":"कल का class 10 बजे शुरू होगा।","voice":"preset_meera"}' \\
  --output lesson-01.mp3`}</Code>
          <p className="text-muted">
            Returns raw audio. Response headers carry <code className="font-mono text-[0.85rem] text-ink">X-Characters-Billed</code>,{" "}
            <code className="font-mono text-[0.85rem] text-ink">X-Credits-Remaining</code> and{" "}
            <code className="font-mono text-[0.85rem] text-ink">X-Provenance-Id</code>. Optional fields:{" "}
            <code className="font-mono text-[0.85rem] text-ink">response_format</code> (mp3, wav, pcm, opus),{" "}
            <code className="font-mono text-[0.85rem] text-ink">sample_rate</code>, <code className="font-mono text-[0.85rem] text-ink">speed</code> (0.5 to 2.0),{" "}
            <code className="font-mono text-[0.85rem] text-ink">language</code> (hi, en; detected from script if omitted),{" "}
            <code className="font-mono text-[0.85rem] text-ink">disclosure</code> (metadata, audible, both).
          </p>
          <Code>{`from openai import OpenAI

client = OpenAI(base_url="${API_BASE}/v1", api_key="boli_live_...")
client.audio.speech.create(model="boli-flash-1", voice="preset_meera",
                           input="नमस्ते, आज का lesson शुरू करें।").write_to_file("hello.mp3")`}</Code>

          <h2 id="voices">Voices</h2>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-ink/20 text-muted"><tr><th className="py-2 pr-4 font-medium">Voice id</th><th className="py-2 pr-4 font-medium">Name</th><th className="py-2 font-medium">Best for</th></tr></thead>
            <tbody className="divide-y divide-line">
              {VOICES.map((v) => (
                <tr key={v.id}><td className="py-2 pr-4 font-mono text-xs">{v.id}</td><td className="py-2 pr-4">{v.name}</td><td className="py-2">{v.lang}</td></tr>
              ))}
            </tbody>
          </table>

          <h2 id="transcription">Speech to text</h2>
          <p className="text-muted">OpenAI-compatible multipart upload. <code className="font-mono text-[0.85rem] text-ink">whisper-1</code> is accepted as an alias.</p>
          <Code>{`curl ${API_BASE}/v1/audio/transcriptions \\
  -H "Authorization: Bearer $BOLI_API_KEY" \\
  -F file=@lecture.m4a \\
  -F model=boli-transcribe-1 \\
  -F response_format=verbose_json`}</Code>
          <p className="text-muted">
            <code className="font-mono text-[0.85rem] text-ink">response_format</code>: json, text, verbose_json (segments and word timings), srt, vtt. Up to 25 MB.
            Billed at 15 credits per second of audio while pricing is finalised.
          </p>

          <h2 id="endpoints">Endpoints</h2>
          <ul className="space-y-1 font-mono text-[0.85rem]">
            <li>POST /v1/audio/speech</li>
            <li>POST /v1/audio/transcriptions</li>
            <li>GET /v1/models · GET /v1/voices · GET /v1/voices/{"{id}"}</li>
            <li>GET /v1/credits</li>
            <li>GET /v1/health <span className="font-sans text-muted">(no auth)</span></li>
            <li>GET <a className="underline" href="/v1/openapi.json">/v1/openapi.json</a></li>
          </ul>

          <h2 id="errors">Errors</h2>
          <p className="text-muted">Every error has the same envelope with a request_id. Out of credits is 402, never 429.</p>
          <table className="w-full text-left text-sm">
            <tbody className="divide-y divide-line">
              {ERRORS.map(([s, t, d]) => (
                <tr key={t} id={`errors-${t}`}>
                  <td className="tnum py-2 pr-4 font-mono">{s}</td>
                  <td className="py-2 pr-4 font-mono text-xs">{t}</td>
                  <td className="py-2 text-muted">{d}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </article>
      </div>
      <SiteFooter />
    </>
  );
}
