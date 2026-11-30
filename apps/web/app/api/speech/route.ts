// Studio proxy: the browser never holds an API key; the server uses a held demo key (PRD section 7.4).
import { MODELS, VOICES } from "@/lib/site";

const MAX_DEMO_CHARS = 500;
const PASS_HEADERS = ["x-provenance-id", "x-characters-billed", "x-credits-remaining", "x-audio-seconds", "x-request-id"];

export async function POST(req: Request): Promise<Response> {
  let body: { model?: unknown; voice?: unknown; input?: unknown };
  try {
    body = (await req.json()) as typeof body;
  } catch {
    return Response.json({ error: { message: "Invalid JSON." } }, { status: 400 });
  }
  const { model, voice, input } = body;
  if (
    typeof input !== "string" || input.trim().length === 0 || input.length > MAX_DEMO_CHARS ||
    !MODELS.some((m) => m.id === model) || !VOICES.some((v) => v.id === voice)
  ) {
    return Response.json({ error: { message: `Enter 1-${MAX_DEMO_CHARS} characters and pick a model and voice.` } }, { status: 400 });
  }
  const upstream = await fetch(`${process.env.GATEWAY_INTERNAL_URL}/v1/audio/speech`, {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.DEMO_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ model, voice, input, response_format: "mp3" }),
  });
  const headers = new Headers({ "Content-Type": upstream.headers.get("content-type") ?? "application/json" });
  for (const h of PASS_HEADERS) {
    const v = upstream.headers.get(h);
    if (v) headers.set(h, v);
  }
  return new Response(upstream.body, { status: upstream.status, headers });
}
