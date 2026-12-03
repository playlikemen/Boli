// Anonymous landing-page demo: server-held demo key, short inputs only (PRD section 7.4).
import { relay } from "@/lib/gateway";
import { VOICES } from "@/lib/site";

const MAX_DEMO_CHARS = 300;
const DEMO_MODELS = ["boli-expressive-1", "boli-flash-1"];
const PASS_HEADERS = ["x-audio-seconds", "x-characters-billed", "x-provenance-id", "x-request-id", "x-model-version"];

// The natural model runs on CPU and takes most of a minute, so identical demo requests (the built-in
// samples above all) are served from memory after the first time. Bounded; oldest entry evicted first.
type Cached = { audio: ArrayBuffer; headers: Record<string, string> };
const cache = new Map<string, Cached>();
const MAX_CACHED = 96;

export async function POST(req: Request): Promise<Response> {
  const body = (await req.json().catch(() => null)) as { voice?: unknown; input?: unknown; model?: unknown } | null;
  const voice = body?.voice;
  const input = body?.input;
  const model = typeof body?.model === "string" && DEMO_MODELS.includes(body.model) ? body.model : DEMO_MODELS[0];
  if (typeof input !== "string" || !input.trim() || input.length > MAX_DEMO_CHARS || !VOICES.some((v) => v.id === voice)) {
    return Response.json({ error: { message: `Enter 1-${MAX_DEMO_CHARS} characters and pick a voice.` } }, { status: 400 });
  }
  const key = `${model}|${voice}|${input}`;
  const hit = cache.get(key);
  if (hit) {
    return new Response(hit.audio, { headers: { "Content-Type": "audio/mpeg", "X-Demo-Cache": "hit", ...hit.headers } });
  }
  const upstream = await fetch(`${process.env.GATEWAY_INTERNAL_URL}/v1/audio/speech`, {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.DEMO_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ model, voice, input, response_format: "mp3" }),
  });
  if (!upstream.ok) return relay(upstream);
  const audio = await upstream.arrayBuffer();
  const headers: Record<string, string> = {};
  for (const h of PASS_HEADERS) {
    const v = upstream.headers.get(h);
    if (v) headers[h] = v;
  }
  if (cache.size >= MAX_CACHED) cache.delete(cache.keys().next().value as string);
  cache.set(key, { audio, headers });
  return new Response(audio, { headers: { "Content-Type": "audio/mpeg", ...headers } });
}
