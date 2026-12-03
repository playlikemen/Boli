// https://<host>/mcp is the documented MCP URL; the server itself lives on the gateway at /v1/mcp.
const FORWARD = ["authorization", "x-api-key", "content-type", "accept", "mcp-protocol-version", "mcp-session-id"];

async function forward(req: Request): Promise<Response> {
  const headers = new Headers();
  for (const h of FORWARD) {
    const v = req.headers.get(h);
    if (v) headers.set(h, v);
  }
  const upstream = await fetch(`${process.env.GATEWAY_INTERNAL_URL}/v1/mcp`, {
    method: req.method,
    headers,
    body: req.method === "POST" ? await req.text() : undefined,
  });
  const out = new Headers();
  for (const h of ["content-type", "www-authenticate", "allow", "x-request-id"]) {
    const v = upstream.headers.get(h);
    if (v) out.set(h, v);
  }
  return new Response(upstream.status === 202 ? null : await upstream.arrayBuffer(), { status: upstream.status, headers: out });
}

export const POST = forward;
export const GET = forward;
export const DELETE = forward;
