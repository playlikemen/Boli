import { headers } from "next/headers";
import Link from "next/link";
import { IconArrow, IconGithub } from "@/components/icons";
import { ReadAlong } from "@/components/read-along";
import { SiteFooter, SiteHeader } from "@/components/site-chrome";
import { auth } from "@/lib/auth";
import { API_BASE, PLANS, REPO_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

const CURL = `curl ${API_BASE}/v1/audio/speech \\
  -H "Authorization: Bearer $BOLI_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"model":"boli-flash-1",
       "input":"कल का class 10 बजे शुरू होगा।",
       "voice":"preset_meera"}' \\
  --output class.mp3`;

const PY = `import os
from openai import OpenAI

boli = OpenAI(base_url="${API_BASE}/v1",
              api_key=os.environ["BOLI_API_KEY"])

boli.audio.speech.create(
    model="boli-flash-1",
    voice="preset_meera",
    input="कल का class 10 बजे शुरू होगा।",
).write_to_file("class.mp3")`;

const STT = `curl ${API_BASE}/v1/audio/transcriptions \\
  -H "Authorization: Bearer $BOLI_API_KEY" \\
  -F file=@lecture.m4a \\
  -F model=boli-transcribe-1 \\
  -F response_format=srt`;

const SRT = `1
00:00:00,000 --> 00:00:03,120
आज हम Newton के तीन laws पढ़ेंगे।

2
00:00:03,120 --> 00:00:06,480
पहला law inertia के बारे में है।`;

const TAGGED = `नमस्ते! [excited] आज का result आ गया है,
₹1,250 की scholarship मिली! [laughs]
[pause 1s] [whispers] पर अभी किसी को मत बताना।
[normal] [voice:arjun] अरे वाह, बधाई हो! [sighs]
काश मुझे भी मिलती।`;

const TAG_GROUPS: [string, string][] = [
  ["Delivery", "[excited] [happy] [whispers] [sad] [angry] [shouts] [calm] [serious] [nervous] [slow] [fast]"],
  ["Reactions", "[laughs] [chuckles] [giggles] [sighs] [gasps] [hmm] [clears throat] [um] [wow] [oh] [aww]"],
  ["Timing", "[short pause] [pause] [long pause] [pause 2s] [pause 500ms]"],
  ["Speakers", "[voice:meera] [voice:arjun] [voice:kavya] ... switch mid-script"],
];

const MCP_CLAUDE = `claude mcp add --transport http boli ${API_BASE}/mcp \\
  --header "Authorization: Bearer $BOLI_API_KEY"`;

const PAPERWORK: [string, string, string][] = [
  ["Provenance", "X-Provenance-Id", "Every clip gets a permanent record of the model, version, voice and disclosure that made it."],
  ["Disclosure", "disclosure: metadata | audible | both", "Choose how a clip declares it is synthetic. Cloned real voices are forced to include an audible notice."],
  ["Consent", "voice_consents", "A cloned voice cannot reach ready without a verified, unrevoked consent record. The database refuses it."],
  ["Ledger", "reserve, commit, release", "Credits are held before a job and settled after. Out of credits returns 402, never a surprise bill."],
];

function Code({ children, label }: { children: string; label: string }) {
  return (
    <figure className="min-w-0">
      <figcaption className="mb-2 text-sm text-muted">{label}</figcaption>
      <pre className="overflow-x-auto rounded-xl bg-ink p-5 font-mono text-[0.82rem] leading-relaxed text-paper/90">{children}</pre>
    </figure>
  );
}

export default async function Home() {
  const session = await auth.api.getSession({ headers: await headers() }).catch(() => null);
  return (
    <>
      <SiteHeader signedIn={Boolean(session)} />
      <main>
        <section className="mx-auto max-w-6xl px-6 pb-24 pt-10 sm:pt-16">
          <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr] lg:items-end">
            <h1 className="text-[clamp(2rem,4vw,3.1rem)] font-semibold leading-[1.08] tracking-[-0.025em]">
              Voice APIs that speak Hinglish, and keep the paperwork.
            </h1>
            <p className="max-w-[46ch] text-lg leading-relaxed text-muted lg:pb-1.5">
              Open-source text-to-speech and transcription for Hindi, Hinglish and English. OpenAI-compatible, with a
              provenance record on every clip.
            </p>
          </div>
          <div className="mt-14 border-t border-line pt-10">
            <ReadAlong />
          </div>
        </section>

        <section className="border-y border-line bg-paper-2/60">
          <div className="mx-auto max-w-6xl px-6 py-20">
            <div className="flex flex-wrap items-end justify-between gap-6">
              <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">Change the base URL. Keep your code.</h2>
              <Link href="/sign-up" className="inline-flex items-center gap-2 font-medium text-sindoor hover:text-sindoor-2">
                Get a key, 20,000 free characters <IconArrow />
              </Link>
            </div>
            <div className="mt-10 grid gap-6 lg:grid-cols-2">
              <Code label="curl">{CURL}</Code>
              <Code label="Python, with the OpenAI SDK you already use">{PY}</Code>
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 py-24">
          <div className="grid gap-12 lg:grid-cols-[1fr_1fr] lg:items-start">
            <div>
              <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">Direct the delivery, inline.</h2>
              <p className="mt-4 max-w-[46ch] leading-relaxed text-muted">
                Write the emotion where it happens. Tags change how the next words are spoken, drop in a laugh or a
                sigh, hold a pause, or hand the line to a second voice. Numbers, rupees and clock times are read the
                way a Hindi speaker says them.
              </p>
              <dl className="mt-8 divide-y divide-line border-y border-line">
                {TAG_GROUPS.map(([group, tags]) => (
                  <div key={group} className="grid gap-1 py-4 sm:grid-cols-[6.5rem_1fr] sm:gap-4">
                    <dt className="font-semibold">{group}</dt>
                    <dd className="font-mono text-[0.8rem] leading-relaxed text-sindoor">{tags}</dd>
                  </div>
                ))}
              </dl>
              <p className="mt-4 text-sm text-muted">
                On boli-expressive-1 tags set the model&apos;s own emotional intensity. On the fast boli-flash-1,
                Boli shapes pace, pitch and loudness per phrase instead. Reactions are spoken, not recorded.
              </p>
            </div>
            <figure className="lg:sticky lg:top-8">
              <figcaption className="mb-2 text-sm text-muted">One request, two voices, four moods</figcaption>
              <pre className="whitespace-pre-wrap rounded-xl bg-ink p-6 font-display text-[1.2rem] leading-relaxed text-paper">
                {TAGGED.split(/(\[[^\]]+\])/).map((part, i) =>
                  part.startsWith("[") ? (
                    <span key={i} className="font-mono text-[0.8em] text-haldi">{part}</span>
                  ) : (
                    part
                  ),
                )}
              </pre>
              <Link href="/sign-up" className="mt-4 inline-flex items-center gap-2 font-medium text-sindoor hover:text-sindoor-2">
                Try it in the playground <IconArrow />
              </Link>
            </figure>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 pb-24">
          <div className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr]">
            <div>
              <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">Every clip carries its paperwork.</h2>
              <p className="mt-4 max-w-[42ch] leading-relaxed text-muted">
                India&apos;s 2026 IT Rules ask anyone generating synthetic audio to label it, keep provenance and take
                down abuse fast. Boli builds that into the API instead of leaving it to you.
              </p>
            </div>
            <dl className="divide-y divide-line border-y border-line">
              {PAPERWORK.map(([term, code, desc]) => (
                <div key={term} className="grid gap-2 py-6 sm:grid-cols-[9rem_1fr] sm:gap-6">
                  <dt className="font-semibold">{term}</dt>
                  <dd>
                    <code className="font-mono text-[0.8rem] text-sindoor">{code}</code>
                    <p className="mt-1.5 leading-relaxed text-muted">{desc}</p>
                  </dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <section className="bg-ink text-paper">
          <div className="mx-auto grid max-w-6xl gap-12 px-6 py-24 lg:grid-cols-2">
            <div>
              <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">It listens, too.</h2>
              <p className="mt-4 max-w-[44ch] leading-relaxed text-paper/70">
                Upload a lecture, a call or a voice note and get text, word timings, or ready-to-burn SRT and VTT captions.
                Code-mixed speech stays code-mixed.
              </p>
              <pre className="mt-8 overflow-x-auto rounded-xl border border-paper/15 p-5 font-mono text-[0.82rem] leading-relaxed text-paper/85">{STT}</pre>
            </div>
            <figure>
              <figcaption className="mb-2 text-sm text-paper/60">lecture.srt</figcaption>
              <pre className="whitespace-pre-wrap rounded-xl bg-paper p-6 font-mono text-[0.95rem] leading-relaxed text-ink">{SRT}</pre>
            </figure>
          </div>
        </section>

        <section className="border-b border-line">
          <div className="mx-auto grid max-w-6xl gap-12 px-6 py-24 lg:grid-cols-2">
            <div>
              <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">Give your agent a voice.</h2>
              <p className="mt-4 max-w-[44ch] leading-relaxed text-muted">
                Boli is also an MCP server. Claude, Cursor, Codex or any MCP client can speak text, transcribe a
                recording, list voices and check credits with the same key and the same billing as the API.
              </p>
              <ul className="mt-6 space-y-1.5 font-mono text-[0.85rem]">
                <li>text_to_speech</li>
                <li>transcribe_audio</li>
                <li>list_voices · list_expression_tags · get_credits</li>
              </ul>
            </div>
            <div className="space-y-6">
              <Code label="Claude Code">{MCP_CLAUDE}</Code>
              <p className="text-sm text-muted">
                Any other client: server URL <code className="font-mono text-ink">{API_BASE}/mcp</code>, header{" "}
                <code className="font-mono text-ink">Authorization: Bearer boli_live_...</code>
              </p>
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-6 py-24">
          <div className="grid gap-12 lg:grid-cols-[1fr_1fr]">
            <div>
              <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">Open source, all the way down.</h2>
              <p className="mt-4 max-w-[44ch] leading-relaxed text-muted">
                The platform is MIT licensed and every model has commercially usable weights. Run the whole stack on one
                machine with Docker, no GPU required.
              </p>
              <a href={REPO_URL} className="mt-8 inline-flex items-center gap-2 rounded-md border border-ink px-4 py-2.5 font-medium hover:bg-ink hover:text-paper">
                <IconGithub /> playlikemen/Boli
              </a>
            </div>
            <div className="space-y-8">
              <table className="w-full text-left text-[0.95rem]">
                <caption className="mb-3 text-left text-sm text-muted">Models behind the API</caption>
                <thead className="border-b border-ink/20 text-sm text-muted">
                  <tr><th className="py-2 pr-4 font-medium">Boli model</th><th className="py-2 pr-4 font-medium">Engine</th><th className="py-2 font-medium">Weights</th></tr>
                </thead>
                <tbody className="divide-y divide-line">
                  <tr><td className="py-3 pr-4 font-mono text-[0.85rem]">boli-expressive-1</td><td className="py-3 pr-4">Chatterbox Multilingual, 23 languages</td><td className="py-3">MIT</td></tr>
                  <tr><td className="py-3 pr-4 font-mono text-[0.85rem]">boli-flash-1</td><td className="py-3 pr-4">Kokoro-82M</td><td className="py-3">Apache-2.0</td></tr>
                  <tr><td className="py-3 pr-4 font-mono text-[0.85rem]">boli-global-1</td><td className="py-3 pr-4">Qwen3-TTS 0.6B, 10 languages</td><td className="py-3">Apache-2.0</td></tr>
                  <tr><td className="py-3 pr-4 font-mono text-[0.85rem]">boli-lite-1</td><td className="py-3 pr-4">Kitten TTS nano</td><td className="py-3">Apache-2.0</td></tr>
                  <tr><td className="py-3 pr-4 font-mono text-[0.85rem]">boli-transcribe-1</td><td className="py-3 pr-4">Whisper large-v3-turbo</td><td className="py-3">MIT</td></tr>
                  <tr className="text-muted"><td className="py-3 pr-4 font-mono text-[0.85rem]">boli-indic-1</td><td className="py-3 pr-4">IndicF5, 11 Indian languages</td><td className="py-3">MIT, coming</td></tr>
                </tbody>
              </table>
              <pre className="overflow-x-auto rounded-xl bg-paper-2 p-5 font-mono text-[0.82rem] leading-relaxed">{`git clone ${REPO_URL}
./infra/scripts/init-env.sh   # random secrets
./infra/scripts/deploy.sh`}</pre>
            </div>
          </div>
        </section>

        <section id="pricing" className="border-t border-line bg-paper-2/60">
          <div className="mx-auto max-w-6xl px-6 py-24">
            <h2 className="font-display text-[clamp(1.8rem,3.2vw,2.6rem)] leading-tight">Pricing</h2>
            <p className="mt-3 max-w-[60ch] text-muted">
              One credit is one character. The free tier needs no card and stops at its limit; it never bills. Self-hosting is free.
            </p>
            <div className="mt-10 overflow-x-auto">
              <table className="tnum w-full min-w-[44rem] text-left">
                <thead className="border-b border-ink/20 text-sm text-muted">
                  <tr>
                    {["Plan", "Per month", "Included characters", "Effective per 1M", "Overage per 1M", "Requests/min"].map((h) => (
                      <th key={h} scope="col" className="py-3 pr-4 font-medium">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {PLANS.map((p) => (
                    <tr key={p.name}>
                      <th scope="row" className="py-3.5 pr-4 font-semibold">{p.name}</th>
                      <td className="py-3.5 pr-4">{p.price}</td>
                      <td className="py-3.5 pr-4">{p.chars}</td>
                      <td className="py-3.5 pr-4">{p.rate}</td>
                      <td className="py-3.5 pr-4">{p.overage}</td>
                      <td className="py-3.5 pr-4">{p.rpm}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-6 text-sm text-muted">Paid plans open with checkout. Until then every account starts on Free.</p>
          </div>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
