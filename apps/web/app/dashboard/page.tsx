import type { Metadata } from "next";
import Link from "next/link";
import { IconArrow } from "@/components/icons";
import { control } from "@/lib/control";

export const metadata: Metadata = { title: "Overview - Boli" };

type Overview = {
  balance: number;
  reserved: number;
  daily: { day: string; credits: number; requests: number; audio_seconds: number }[];
  recent: { id: string; capability: string; model_id: string; voice_id: string | null; characters: number; audio_seconds: number; credits_charged: number; provenance_id: string | null; created_at: string }[];
  ledger: { kind: string; amount: number; note: string | null; created_at: string }[];
};

const nf = new Intl.NumberFormat("en-IN");
const SIGN: Record<string, string> = { grant: "+", purchase: "+", refund: "+", adjust: "+", release: "+", reserve: "−", commit: "−", expire: "−" };

function UsageChart({ daily }: { daily: Overview["daily"] }) {
  const max = Math.max(1, ...daily.map((d) => d.credits));
  const total = daily.reduce((s, d) => s + d.credits, 0);
  const reqs = daily.reduce((s, d) => s + d.requests, 0);
  const w = 100 / daily.length;
  return (
    <figure>
      <figcaption className="flex flex-wrap items-baseline justify-between gap-2">
        <span className="font-semibold">Credits used, last 30 days</span>
        <span className="tnum text-sm text-muted">{nf.format(total)} credits · {nf.format(reqs)} requests</span>
      </figcaption>
      <svg viewBox="0 0 100 40" preserveAspectRatio="none" className="mt-4 h-40 w-full" role="img" aria-label={`Daily credit usage, ${nf.format(total)} total`}>
        <line x1="0" x2="100" y1="40" y2="40" stroke="var(--color-line)" strokeWidth="0.4" vectorEffect="non-scaling-stroke" />
        {daily.map((d, i) => {
          const h = (d.credits / max) * 38;
          return (
            <rect key={d.day} x={i * w + w * 0.18} width={w * 0.64} y={40 - h} height={Math.max(h, d.credits ? 0.6 : 0)} rx="0.4" fill={i === daily.length - 1 ? "var(--color-sindoor)" : "var(--color-ink)"}>
              <title>{`${d.day}: ${nf.format(d.credits)} credits, ${d.requests} requests`}</title>
            </rect>
          );
        })}
      </svg>
      <div className="tnum mt-2 flex justify-between text-xs text-muted">
        <span>{daily[0]?.day}</span>
        <span>Today</span>
      </div>
    </figure>
  );
}

export default async function OverviewPage() {
  const o = await control<Overview>("/internal/overview?days=30");
  return (
    <>
      <h1 className="text-[1.75rem] font-semibold tracking-[-0.02em]">Overview</h1>

      <section className="mt-8 grid gap-10 lg:grid-cols-[1fr_20rem]">
        <div>
          <p className="text-sm text-muted">Available credits</p>
          <p className="tnum font-display text-[clamp(2.75rem,6vw,4.25rem)] leading-none">{nf.format(o.balance)}</p>
          <p className="tnum mt-2 text-sm text-muted">
            {o.reserved > 0 ? `${nf.format(o.reserved)} held for running requests. ` : ""}1 credit = 1 character of speech.
          </p>
          <div className="mt-10 rounded-xl border border-line bg-white/50 p-5">
            <UsageChart daily={o.daily} />
          </div>
        </div>

        <section aria-labelledby="ledger">
          <h2 id="ledger" className="font-semibold">Ledger</h2>
          <p className="text-sm text-muted">Append-only. Balance is the sum.</p>
          <ol className="tnum mt-4 divide-y divide-line border-y border-line text-sm">
            {o.ledger.map((e, i) => (
              <li key={i} className="flex items-baseline justify-between gap-3 py-2.5">
                <span>
                  <span className="font-medium capitalize">{e.kind}</span>
                  <span className="block text-xs text-muted">{new Date(e.created_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</span>
                </span>
                <span className={SIGN[e.kind] === "+" ? "text-leaf" : "text-ink"}>
                  {SIGN[e.kind] ?? ""}{nf.format(e.amount)}
                </span>
              </li>
            ))}
          </ol>
        </section>
      </section>

      <section className="mt-14" aria-labelledby="recent">
        <h2 id="recent" className="font-semibold">Recent requests</h2>
        {o.recent.length === 0 ? (
          <div className="mt-4 rounded-xl border border-dashed border-line p-8">
            <p className="font-medium">Nothing generated yet.</p>
            <p className="mt-1 text-muted">Try a voice in the playground, or create a key and call the API.</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link href="/dashboard/playground" className="inline-flex items-center gap-2 rounded-md bg-ink px-4 py-2 font-medium text-paper hover:bg-ink-2">
                Open playground <IconArrow />
              </Link>
              <Link href="/dashboard/keys" className="rounded-md border border-ink/25 px-4 py-2 font-medium hover:border-ink">Create an API key</Link>
            </div>
          </div>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="tnum w-full min-w-[40rem] text-left text-sm">
              <thead className="border-b border-ink/20 text-muted">
                <tr>
                  {["When", "Type", "Model", "Input", "Audio", "Credits", "Provenance"].map((h) => (
                    <th key={h} scope="col" className="py-2 pr-4 font-medium">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {o.recent.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-4 text-muted">{new Date(r.created_at).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })}</td>
                    <td className="py-2.5 pr-4">{r.capability === "asr" ? "Transcribe" : "Speech"}</td>
                    <td className="py-2.5 pr-4 font-mono text-xs">{r.model_id}</td>
                    <td className="py-2.5 pr-4">{r.capability === "asr" ? "-" : `${nf.format(r.characters)} chars`}</td>
                    <td className="py-2.5 pr-4">{r.audio_seconds.toFixed(1)}s</td>
                    <td className="py-2.5 pr-4">{nf.format(r.credits_charged)}</td>
                    <td className="py-2.5 font-mono text-xs text-muted">{r.provenance_id ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}
