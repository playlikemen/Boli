import type { Metadata } from "next";

export const metadata: Metadata = { title: "Status - Boli" };
export const dynamic = "force-dynamic";

type Health = { status: string; models: { id: string; available: boolean; probe_ms: number | null }[] };

async function getHealth(): Promise<Health | null> {
  try {
    const r = await fetch(`${process.env.GATEWAY_INTERNAL_URL}/v1/health`, { cache: "no-store" });
    return r.ok ? ((await r.json()) as Health) : null;
  } catch {
    return null;
  }
}

export default async function Status() {
  const health = await getHealth();
  return (
    <section className="max-w-2xl py-10">
      <h1 className="text-3xl font-semibold tracking-tight">Status</h1>
      <p className="mt-2 text-muted">
        {health === null ? "Gateway unreachable." : health.status === "ok" ? "All models available." : "Degraded."}
      </p>
      <ul className="mt-6 divide-y divide-ink/10">
        {health?.models.map((m) => (
          <li key={m.id} className="flex justify-between py-3 text-sm">
            <span className="font-mono">{m.id}</span>
            <span className={m.available ? "text-green-700" : "text-saffron"}>
              {m.available ? `up · probe ${m.probe_ms} ms` : "down"}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-6 text-xs text-muted">
        Warm and cold-start synthesis latency will be published here once GPU engines replace the mock worker.
      </p>
    </section>
  );
}
