"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { VOICES } from "@/lib/site";
import { IconPlay, IconStop } from "./icons";

const SAMPLES = [
  "नमस्ते! आज के lesson में हम photosynthesis समझेंगे, step by step.",
  "आपका order कल शाम पाँच बजे तक deliver हो जाएगा।",
  "Boli turns any Hindi or English script into natural speech.",
  "[excited] Result आ गया, first division! [laughs] [whispers] पर अभी किसी को मत बताना।",
];
const SAMPLE_LABELS = ["Lesson", "Delivery update", "English", "With emotion"];
const TAG_TOKEN = /^\[[^\]]+\][,.!?।]*$/;

type Proof = { provenance: string; billed: string; seconds: string; requestId: string };

export function ReadAlong() {
  const [text, setText] = useState(SAMPLES[0]);
  const [voice, setVoice] = useState<string>("preset_meera");
  const [model, setModel] = useState<"boli-expressive-1" | "boli-flash-1">("boli-expressive-1");
  const [editing, setEditing] = useState(false);
  const [state, setState] = useState<"idle" | "loading" | "playing">("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [proof, setProof] = useState<Proof | null>(null);
  const audio = useRef<HTMLAudioElement | null>(null);
  const cache = useRef(new Map<string, string>());

  const words = useMemo(() => text.split(/(\s+)/), [text]);
  // Highlight by character share: a word "starts" when playback passes the characters before it.
  const spans = useMemo(() => {
    const total = text.replace(/\s+/g, "").length || 1;
    let seen = 0;
    return words.map((w) => {
      const start = seen / total;
      if (!/^\s+$/.test(w)) seen += w.length;
      return { w, start, end: seen / total };
    });
  }, [words, text]);

  useEffect(() => () => audio.current?.pause(), []);

  async function play() {
    if (state === "playing") {
      audio.current?.pause();
      setState("idle");
      setProgress(0);
      return;
    }
    setError(null);
    const key = `${model}|${voice}|${text}`;
    let url = cache.current.get(key);
    if (!url) {
      setState("loading");
      const r = await fetch("/api/speech", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model, voice, input: text }),
      }).catch(() => null);
      if (!r || !r.ok) {
        const j = (await r?.json().catch(() => null)) as { error?: { message?: string } } | null;
        setError(j?.error?.message ?? "The demo could not reach the speech engine. Try again in a moment.");
        setState("idle");
        return;
      }
      url = URL.createObjectURL(await r.blob());
      cache.current.set(key, url);
      setProof({
        provenance: r.headers.get("x-provenance-id") ?? "",
        billed: r.headers.get("x-characters-billed") ?? "",
        seconds: r.headers.get("x-audio-seconds") ?? "",
        requestId: r.headers.get("x-request-id") ?? "",
      });
    }
    const a = new Audio(url);
    audio.current?.pause();
    audio.current = a;
    a.ontimeupdate = () => setProgress(a.duration ? a.currentTime / a.duration : 0);
    a.onended = () => { setState("idle"); setProgress(1); };
    setState("playing");
    await a.play().catch(() => setState("idle"));
  }

  return (
    <div>
      <div className="min-h-[8.5rem]">
        {editing ? (
          <textarea
            value={text}
            autoFocus
            maxLength={300}
            onChange={(e) => { setText(e.target.value); setProgress(0); }}
            onBlur={() => setEditing(false)}
            aria-label="Text to speak"
            rows={3}
            className="w-full resize-none rounded-lg border border-line bg-paper-2/60 p-3 font-display text-[clamp(1.75rem,4.2vw,3.5rem)] leading-[1.2] focus:outline-none focus-visible:border-sindoor"
          />
        ) : (
          <button
            type="button"
            onClick={() => setEditing(true)}
            className="w-full cursor-text text-left font-display text-[clamp(1.75rem,4.2vw,3.5rem)] leading-[1.2]"
            aria-label="Edit the sentence"
          >
            {spans.map((s, i) => {
              const st = state === "idle" && progress === 0 ? "spoken" : progress >= s.end ? "spoken" : progress >= s.start ? "now" : "ahead";
              if (/^\s+$/.test(s.w)) return s.w;
              if (TAG_TOKEN.test(s.w))
                return (
                  <span key={i} className="mx-0.5 inline-block -translate-y-[0.35em] rounded-full bg-sindoor/10 px-2.5 py-0.5 align-middle font-mono text-[0.32em] tracking-normal text-sindoor">
                    {s.w}
                  </span>
                );
              return <span key={i} className="word" data-state={st}>{s.w}</span>;
            })}
          </button>
        )}
      </div>

      <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-4">
        <button
          type="button"
          onClick={play}
          disabled={state === "loading" || text.trim().length === 0}
          className="inline-flex items-center gap-2.5 rounded-full bg-sindoor py-3 pl-4 pr-5 font-medium text-paper shadow-[0_6px_18px_-8px_rgb(184_50_26/0.7)] transition-colors hover:bg-sindoor-2 disabled:opacity-60"
        >
          {state === "playing" ? <IconStop /> : <IconPlay />}
          {state === "loading" ? "Synthesising..." : state === "playing" ? "Stop" : "Speak it"}
        </button>
        <fieldset className="inline-flex rounded-full bg-paper-2 p-1 text-sm" aria-label="Model">
          {([
            ["boli-expressive-1", "Natural"],
            ["boli-flash-1", "Fast"],
          ] as const).map(([id, label]) => (
            <label key={id} className="cursor-pointer">
              <input type="radio" name="model" value={id} checked={model === id} onChange={() => setModel(id)} className="peer sr-only" />
              <span className="block rounded-full px-3 py-1 text-muted transition-colors peer-checked:bg-paper peer-checked:text-ink peer-checked:shadow-[0_1px_3px_rgb(29_25_19/0.15)] peer-focus-visible:outline-2 peer-focus-visible:outline-sindoor">
                {label}
              </span>
            </label>
          ))}
        </fieldset>
        <fieldset className="flex flex-wrap gap-1.5" aria-label="Voice">
          {VOICES.slice(0, 4).map((v) => (
            <label key={v.id} className="cursor-pointer">
              <input type="radio" name="voice" value={v.id} checked={voice === v.id} onChange={() => setVoice(v.id)} className="peer sr-only" />
              <span className="block rounded-full border border-line px-3.5 py-1.5 text-sm text-muted transition-colors peer-checked:border-ink peer-checked:bg-ink peer-checked:text-paper peer-focus-visible:outline-2 peer-focus-visible:outline-sindoor hover:border-ink/40">
                {v.name}
              </span>
            </label>
          ))}
        </fieldset>
        <div className="flex gap-3 text-sm text-muted">
          {SAMPLES.map((s, i) => (
            <button key={s} type="button" onClick={() => { setText(s); setProgress(0); }} className="underline decoration-line hover:text-ink hover:decoration-ink">
              {SAMPLE_LABELS[i]}
            </button>
          ))}
        </div>
      </div>

      <p role="status" className="mt-5 min-h-6 font-mono text-[0.8rem] text-muted">
        {error ? (
          <span className="text-sindoor">{error}</span>
        ) : proof ? (
          <>
            200 OK · {proof.seconds}s audio · {proof.billed} credits · <span className="text-ink">{proof.provenance}</span>
          </>
        ) : (
          state === "loading" && model === "boli-expressive-1"
            ? "Natural voice runs on CPU in this preview: new text takes up to a minute. Samples are instant."
            : "Click the sentence to rewrite it. Runs the real API, billing and provenance path."
        )}
      </p>
    </div>
  );
}
