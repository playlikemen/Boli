import "server-only";

export const PASS_HEADERS = [
  "x-provenance-id",
  "x-characters-billed",
  "x-credits-billed",
  "x-credits-remaining",
  "x-audio-seconds",
  "x-request-id",
  "x-model-version",
];

/** Copy the upstream response through, keeping only headers the UI needs. */
export function relay(upstream: Response): Response {
  const headers = new Headers({ "Content-Type": upstream.headers.get("content-type") ?? "application/json" });
  for (const h of PASS_HEADERS) {
    const v = upstream.headers.get(h);
    if (v) headers.set(h, v);
  }
  return new Response(upstream.body, { status: upstream.status, headers });
}
