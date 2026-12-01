import type { Metadata } from "next";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";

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
    <>
    <SiteHeader signedIn={false} />
    <section className="mx-auto max-w-2xl px-6 pb-24 pt-6">
      <h1 className="text-3xl font-semibold tracking-tight">Status</h1>
      <p className="mt-2 text-muted">
        {health === null ? "Gateway unreachable." : health.status === "ok" ? "All models available." : "Degraded."}
      </p>
      <ul className="mt-6 divide-y divide-ink/10">
        {health?.models.map((m) => (
          <li key={m.id} className="flex justify-between py-3 text-sm">
            <span className="font-mono">{m.id}</span>
            <span className={m.available ? "text-leaf" : "text-sindoor"}>
              {m.available ? `operational · ${m.probe_ms} ms` : "down"}
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-6 text-xs text-muted">
        Models run on CPU in this preview. Warm and cold-start latency figures will be published here once measured.
      </p>
    </section>
    <SiteFooter />
    </>
  );
}
