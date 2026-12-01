import { headers } from "next/headers";
import { auth } from "@/lib/auth";
import { relay } from "@/lib/gateway";
import { studioFetch } from "@/lib/studio";

export async function POST(req: Request): Promise<Response> {
  if (!(await auth.api.getSession({ headers: await headers() }))) {
    return Response.json({ error: { message: "Sign in first." } }, { status: 401 });
  }
  const upstream = await studioFetch("/v1/audio/speech", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: await req.text(),
  });
  return relay(upstream);
}
