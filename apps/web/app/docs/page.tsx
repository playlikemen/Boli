import type { Metadata } from "next";
import { API_BASE } from "@/lib/site";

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
  return <pre className="overflow-x-auto rounded-lg bg-ink p-4 font-mono text-sm text-paper">{children}</pre>;
}

export default function Docs() {
  return (
    <article className="max-w-3xl space-y-8 py-10">
      <h1 className="text-3xl font-semibold tracking-tight">Quickstart</h1>
      <p className="text-muted">
        Base URL <code className="font-mono">{API_BASE}/v1</code>. Authenticate with{" "}
        <code className="font-mono">Authorization: Bearer boli_live_...</code>. Self-serve keys are coming with sign-up; during the
        preview, keys are issued on request.
      </p>

      <h2 className="text-xl font-semibold">Generate speech</h2>
      <Code>{`curl ${API_BASE}/v1/audio/speech \\
  -H "Authorization: Bearer $BOLI_API_KEY" \\
  -H "Content-Type: application/json" \\
  -H "Idempotency-Key: lesson-01" \\
  -d '{"model":"boli-indic-1","input":"कल का class 10 बजे शुरू होगा।","voice":"preset_meera"}' \\
  --output lesson-01.mp3`}</Code>
      <p className="text-sm text-muted">
        Returns raw audio bytes. Headers include <code className="font-mono">X-Characters-Billed</code>,{" "}
        <code className="font-mono">X-Credits-Remaining</code> and <code className="font-mono">X-Provenance-Id</code>. Fields:{" "}
        <code className="font-mono">response_format</code> (mp3, wav, pcm, opus), <code className="font-mono">sample_rate</code>,{" "}
        <code className="font-mono">speed</code> (0.5-2.0), <code className="font-mono">seed</code>,{" "}
        <code className="font-mono">disclosure</code> (metadata, audible, both).
      </p>

      <h2 className="text-xl font-semibold">With the OpenAI SDK</h2>
      <Code>{`from openai import OpenAI

client = OpenAI(base_url="${API_BASE}/v1", api_key="boli_live_...")
audio = client.audio.speech.create(model="boli-indic-1", voice="preset_meera",
                                   input="नमस्ते, आज का lesson शुरू करें।")
audio.write_to_file("hello.mp3")`}</Code>

      <h2 className="text-xl font-semibold">Other endpoints</h2>
      <ul className="list-disc space-y-1 pl-6 font-mono text-sm">
        <li>GET /v1/models</li>
        <li>GET /v1/voices, GET /v1/voices/{"{id}"}</li>
        <li>GET /v1/credits</li>
        <li>GET /v1/health (no auth)</li>
        <li>
          OpenAPI: <a className="underline" href="/v1/openapi.json">/v1/openapi.json</a>
        </li>
      </ul>

      <h2 className="text-xl font-semibold" id="errors">Errors</h2>
      <p className="text-sm text-muted">Every error has the same envelope with a request_id. Out of credits is 402, never 429.</p>
      <table className="w-full text-left text-sm">
        <tbody>
          {ERRORS.map(([s, t, d]) => (
            <tr key={t} id={`errors-${t}`} className="border-b border-ink/5">
              <td className="py-1.5 pr-4 font-mono">{s}</td>
              <td className="py-1.5 pr-4 font-mono">{t}</td>
              <td className="py-1.5 text-muted">{d}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </article>
  );
}
