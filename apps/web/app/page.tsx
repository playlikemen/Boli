import Link from "next/link";
import { API_BASE, PLANS } from "@/lib/site";

const curl = `curl ${API_BASE}/v1/audio/speech \\
  -H "Authorization: Bearer $BOLI_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"model":"boli-indic-1","input":"नमस्ते, आज का lesson शुरू करें।","voice":"preset_meera"}' \\
  --output hello.mp3`;

export default function Home() {
  return (
    <>
      <section className="py-16">
        <p className="mb-4 text-sm font-medium text-saffron">Hindi · Hinglish · Indic</p>
        <h1 className="max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
          Voice APIs that speak Hinglish, and keep the paperwork.
        </h1>
        <p className="mt-6 max-w-2xl text-lg text-muted">
          One API for text-to-speech across Indian languages. Every clip ships with a provenance record and an
          AI-disclosure setting, so you can publish synthetic audio under India&apos;s 2026 IT Rules.
        </p>
        <div className="mt-8 flex gap-3">
          <Link href="/studio" className="rounded-md bg-ink px-5 py-2.5 text-sm font-medium text-paper hover:bg-ink/85">
            Try the Studio
          </Link>
          <Link href="/docs" className="rounded-md border border-ink/20 px-5 py-2.5 text-sm font-medium hover:border-ink/50">
            Read the docs
          </Link>
        </div>
      </section>

      <section aria-labelledby="quick">
        <h2 id="quick" className="mb-3 text-sm font-medium text-muted">OpenAI-compatible. Change the base URL and go.</h2>
        <pre className="overflow-x-auto rounded-lg bg-ink p-5 font-mono text-sm leading-relaxed text-paper">{curl}</pre>
      </section>

      <section className="mt-20 grid gap-10 sm:grid-cols-3">
        {[
          ["Provenance on every clip", "Each generation gets a prv_ id recording model, voice and disclosure. Returned in X-Provenance-Id."],
          ["Consent before cloning", "Cloned voices need a verified consent record, enforced in the database. Every clone goes through human review."],
          ["Credits you can audit", "Append-only ledger. Reserve, then commit what you used. Out of credits returns 402, never a surprise bill."],
        ].map(([t, d]) => (
          <div key={t}>
            <h3 className="font-semibold">{t}</h3>
            <p className="mt-2 text-sm text-muted">{d}</p>
          </div>
        ))}
      </section>

      <section className="mt-20" aria-labelledby="pricing">
        <h2 id="pricing" className="text-2xl font-semibold tracking-tight">Pricing</h2>
        <p className="mt-2 text-sm text-muted">1 credit = 1 character. Free tier needs no card and stops at its limit; it never bills.</p>
        <div className="mt-6 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-ink/15 text-muted">
              <tr>
                {["Plan", "Per month", "Included chars", "Effective / 1M", "Overage / 1M", "RPM", "Clone slots"].map((h) => (
                  <th key={h} className="py-2 pr-4 font-medium">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {PLANS.map((p) => (
                <tr key={p.name} className="border-b border-ink/5">
                  <td className="py-2 pr-4 font-medium">{p.name}</td>
                  <td className="py-2 pr-4">{p.price}</td>
                  <td className="py-2 pr-4">{p.chars}</td>
                  <td className="py-2 pr-4">{p.rate}</td>
                  <td className="py-2 pr-4">{p.overage}</td>
                  <td className="py-2 pr-4">{p.rpm}</td>
                  <td className="py-2 pr-4">{p.clones}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-4 text-sm text-muted">
          Need finished audio instead of characters? Narration with captions is priced per finished minute. Enterprise starts at $2,000/month with a dedicated endpoint.
        </p>
      </section>
    </>
  );
}
