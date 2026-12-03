import type { Metadata } from "next";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { API_BASE, EXPRESSION_TAGS, VOICES } from "@/lib/site";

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
  ["expressions", "Expressions"],
  ["normalisation", "Numbers and money"],
  ["models", "Models"],
  ["voices", "Voices"],
  ["transcription", "Speech to text"],
  ["mcp", "MCP server"],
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

          <h2 id="expressions">Expressions</h2>
          <p className="text-muted">
            Put tags in square brackets inside <code className="font-mono text-[0.85rem] text-ink">input</code>. A delivery tag changes how the following words are
            spoken until the next delivery tag or <code className="font-mono text-[0.85rem] text-ink">[normal]</code>. Reactions and pauses are inserted where they
            appear. <code className="font-mono text-[0.85rem] text-ink">[voice:arjun]</code> hands the following text to another preset voice. Tags are billed as
            characters like any other text. Unknown bracketed text, such as <code className="font-mono text-[0.85rem] text-ink">[1]</code>, is spoken as written.
          </p>
          <Code>{`curl ${API_BASE}/v1/audio/speech \\
  -H "Authorization: Bearer $BOLI_API_KEY" -H "Content-Type: application/json" \\
  -d '{"model":"boli-flash-1","voice":"preset_meera",
       "input":"[excited] Result आ गया! [laughs] [pause 1s] [whispers] किसी को मत बताना। [normal] [voice:arjun] बधाई हो!"}' \\
  --output result.mp3`}</Code>
          <table className="w-full text-left text-sm">
            <tbody className="divide-y divide-line">
              {Object.entries(EXPRESSION_TAGS).map(([group, tags]) => (
                <tr key={group}>
                  <th scope="row" className="w-28 py-2 pr-4 align-top font-medium">{group}</th>
                  <td className="py-2 font-mono text-xs leading-relaxed text-sindoor">{tags.map((t) => `[${t}]`).join("  ")}</td>
                </tr>
              ))}
              <tr>
                <th scope="row" className="py-2 pr-4 align-top font-medium">Speaker</th>
                <td className="py-2 font-mono text-xs text-sindoor">[voice:meera] [voice:kavya] [voice:arjun] [voice:rohan] [voice:aria] [voice:james]</td>
              </tr>
            </tbody>
          </table>
          <p className="text-muted">
            Aliases work too (<code className="font-mono text-[0.85rem] text-ink">[whispering]</code>, <code className="font-mono text-[0.85rem] text-ink">[laughing]</code>, <code className="font-mono text-[0.85rem] text-ink">[/whispers]</code> to
            close). <code className="font-mono text-[0.85rem] text-ink">[pause 2s]</code> and <code className="font-mono text-[0.85rem] text-ink">[pause 500ms]</code> take 0.05 to 5 seconds. The full list is at 
            <a className="underline" href="/v1/expressions">GET /v1/expressions</a>.
          </p>
          <p className="text-muted">
            How it works: on <code className="font-mono text-[0.85rem] text-ink">boli-expressive-1</code> a delivery tag sets the model&apos;s own emotional intensity and
            reactions are spoken as part of the next sentence. <code className="font-mono text-[0.85rem] text-ink">boli-flash-1</code> has no emotion control, so Boli
            renders each tagged phrase with its own pace, pitch and loudness instead. Reactions are spoken interjections
            (हा हा हा, हाह्ह), not recordings.
          </p>

          <h2 id="normalisation">Numbers and money</h2>
          <p className="text-muted">
            For Hindi and Hinglish input, Boli spells out numbers before synthesis using the Indian system: 
            <code className="font-mono text-[0.85rem] text-ink">₹1,250</code> becomes एक हज़ार दो सौ पचास रुपये, <code className="font-mono text-[0.85rem] text-ink">25,00,000</code> पच्चीस लाख, 
            <code className="font-mono text-[0.85rem] text-ink">10:30 बजे</code> साढ़े दस बजे, <code className="font-mono text-[0.85rem] text-ink">3.5%</code> तीन दशमलव पाँच प्रतिशत, and long digit runs
            like phone numbers are read digit by digit. English-only input is left to the engine. Send 
            <code className="font-mono text-[0.85rem] text-ink">"text_normalization": "off"</code> to disable it.
          </p>

          <h2 id="models">Models</h2>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-ink/20 text-muted"><tr><th className="py-2 pr-4 font-medium">Model</th><th className="py-2 pr-4 font-medium">Sound</th><th className="py-2 font-medium">Languages</th></tr></thead>
            <tbody className="divide-y divide-line">
              <tr><td className="py-2 pr-4 font-mono text-xs">boli-expressive-1</td><td className="py-2 pr-4">Natural, human-like prosody with real emotional intensity. Watermarked. Slower: about 30 s per sentence on the CPU preview.</td><td className="py-2">Hindi, English + 21 more</td></tr>
              <tr><td className="py-2 pr-4 font-mono text-xs">boli-flash-1</td><td className="py-2 pr-4">Fast and cheap, flatter delivery. Good for bulk and previews.</td><td className="py-2">Hindi, English</td></tr>
              <tr><td className="py-2 pr-4 font-mono text-xs">boli-global-1</td><td className="py-2 pr-4">Natural speech for world languages. Slow on the CPU preview.</td><td className="py-2">en, zh, ja, ko, de, fr, ru, pt, es, it</td></tr>
              <tr><td className="py-2 pr-4 font-mono text-xs">boli-lite-1</td><td className="py-2 pr-4">Tiny and very fast, English only.</td><td className="py-2">English</td></tr>
              <tr><td className="py-2 pr-4 font-mono text-xs">boli-transcribe-1</td><td className="py-2 pr-4">Speech to text with word timings.</td><td className="py-2">99 languages</td></tr>
            </tbody>
          </table>
          <p className="text-muted">The same preset voice ids work on every speech model. Text in a language the model cannot speak returns 422 unsupported_language.</p>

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

          <h2 id="mcp">MCP server</h2>
          <p className="text-muted">
            Boli speaks the Model Context Protocol (Streamable HTTP). Point any MCP client at 
            <code className="font-mono text-[0.85rem] text-ink">{API_BASE}/mcp</code> with your API key. Tools: <code className="font-mono text-[0.85rem] text-ink">text_to_speech</code> (returns audio,
            supports tags), <code className="font-mono text-[0.85rem] text-ink">transcribe_audio</code> (public URL or base64; text, srt, vtt or json), 
            <code className="font-mono text-[0.85rem] text-ink">list_voices</code>, <code className="font-mono text-[0.85rem] text-ink">list_expression_tags</code>, <code className="font-mono text-[0.85rem] text-ink">get_credits</code>. Billing and
            limits are the same as the REST API.
          </p>
          <Code>{`# Claude Code
claude mcp add --transport http boli ${API_BASE}/mcp \\
  --header "Authorization: Bearer $BOLI_API_KEY"

# Cursor, Windsurf, Claude Desktop and others (mcp.json)
{ "mcpServers": { "boli": { "url": "${API_BASE}/mcp",
  "headers": { "Authorization": "Bearer boli_live_..." } } } }`}</Code>
          <p className="text-muted">
            Clients that cannot set an Authorization header can send <code className="font-mono text-[0.85rem] text-ink">x-api-key: boli_live_...</code> instead.
          </p>

          <h2 id="endpoints">Endpoints</h2>
          <ul className="space-y-1 font-mono text-[0.85rem]">
            <li>POST /v1/audio/speech</li>
            <li>POST /v1/audio/transcriptions</li>
            <li>GET /v1/models · GET /v1/voices · GET /v1/voices/{"{id}"}</li>
            <li>GET /v1/credits</li>
            <li>GET /v1/expressions <span className="font-sans text-muted">(no auth)</span></li>
            <li>POST /mcp <span className="font-sans text-muted">(MCP, Streamable HTTP)</span></li>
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
