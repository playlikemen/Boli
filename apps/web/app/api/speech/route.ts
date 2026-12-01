// Anonymous landing-page demo: server-held demo key, short inputs only (PRD section 7.4).
import { relay } from "@/lib/gateway";
import { VOICES } from "@/lib/site";

const MAX_DEMO_CHARS = 300;

export async function POST(req: Request): Promise<Response> {
  const body = (await req.json().catch(() => null)) as { voice?: unknown; input?: unknown } | null;
  const voice = body?.voice;
  const input = body?.input;
  if (typeof input !== "string" || !input.trim() || input.length > MAX_DEMO_CHARS || !VOICES.some((v) => v.id === voice)) {
    return Response.json({ error: { message: `Enter 1-${MAX_DEMO_CHARS} characters and pick a voice.` } }, { status: 400 });
  }
  const upstream = await fetch(`${process.env.GATEWAY_INTERNAL_URL}/v1/audio/speech`, {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.DEMO_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ model: "boli-flash-1", voice, input, response_format: "mp3" }),
  });
  return relay(upstream);
}
