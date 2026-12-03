"use client";

import { useRef, useState } from "react";
import { IconDownload, IconMic, IconPlay, IconStop, IconUpload } from "@/components/icons";
import { EXPRESSION_TAGS, VOICES } from "@/lib/site";

const input =
  "mt-1.5 block w-full rounded-lg border border-line bg-white/70 px-3 py-2 text-base focus:border-ink focus:outline-none";

type Clip = { url: string; text: string; voice: string; meta: Record<string, string> };

async function errorMessage(r: Response): Promise<string> {
  const j = (await r.json().catch(() => null)) as { error?: { message?: string } } | null;
  return j?.error?.message ?? `Request failed (${r.status}).`;
}

function TagPalette({ onInsert }: { onInsert: (tag: string) => void }) {
  return (
    <div className="space-y-2.5" aria-label="Expression tags">
      {Object.entries(EXPRESSION_TAGS).map(([group, tags]) => (
        <div key={group} className="flex flex-wrap items-baseline gap-1.5">
          <span className="w-20 shrink-0 text-xs font-medium text-muted">{group}</span>
          {tags.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => onInsert(`[${t}]`)}
              className="rounded-full border border-line px-2.5 py-0.5 font-mono text-xs text-ink/80 transition-colors hover:border-sindoor hover:text-sindoor"
            >
              {t}
            </button>
          ))}
        </div>
      ))}
      <div className="flex flex-wrap items-baseline gap-1.5">
        <span className="w-20 shrink-0 text-xs font-medium text-muted">Speaker</span>
        {VOICES.map((v) => (
          <button
            key={v.id}
            type="button"
            onClick={() => onInsert(`[voice:${v.name.toLowerCase()}]`)}
            className="rounded-full border border-line px-2.5 py-0.5 font-mono text-xs text-ink/80 transition-colors hover:border-sindoor hover:text-sindoor"
          >
            {v.name.toLowerCase()}
          </button>
        ))}
      </div>
    </div>
  );
}

function Speak() {
  const [text, setText] = useState(
    "नमस्ते! [excited] आज का result आ गया है, ₹1,250 की scholarship मिली! [laughs] [pause] [whispers] पर अभी किसी को मत बताना। [normal] [voice:arjun] अरे वाह, बधाई हो!",
  );
  const area = useRef<HTMLTextAreaElement | null>(null);

  function insert(tag: string) {
    const el = area.current;
    const at = el?.selectionStart ?? text.length;
    const end = el?.selectionEnd ?? at;
    const before = text.slice(0, at);
    const piece = `${before && !/\s$/.test(before) ? " " : ""}${tag} `;
    setText(before + piece + text.slice(end));
    requestAnimationFrame(() => {
      el?.focus();
      el?.setSelectionRange(at + piece.length, at + piece.length);
    });
  }
  const [voice, setVoice] = useState("preset_meera");
  const [model, setModel] = useState("boli-expressive-1");
  const [speed, setSpeed] = useState(1);
  const [format, setFormat] = useState("mp3");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [clips, setClips] = useState<Clip[]>([]);

  async function generate(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await fetch("/api/app/speech", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model, voice, input: text, speed, response_format: format }),
      });
      if (!r.ok) return setError(await errorMessage(r));
      const meta: Record<string, string> = {};
      for (const h of ["x-audio-seconds", "x-characters-billed", "x-credits-remaining", "x-provenance-id"]) meta[h] = r.headers.get(h) ?? "";
      const url = URL.createObjectURL(await r.blob());
      setClips((c) => [{ url, text, voice, meta }, ...c].slice(0, 10));
    } catch {
      setError("Could not reach the speech engine. Check your connection and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-10 lg:grid-cols-[1fr_18rem]">
      <form onSubmit={generate} className="space-y-5">
        <label className="block text-sm font-medium">
          Text
          <textarea ref={area} value={text} onChange={(e) => setText(e.target.value)} rows={7} maxLength={5000} className={`${input} font-display text-xl leading-relaxed`} />
          <span className="tnum mt-1 block text-xs font-normal text-muted">{text.length} characters · costs {text.length} credits</span>
        </label>
        <TagPalette onInsert={insert} />
        <p className="text-xs text-muted">
          Tags change delivery until the next tag or <code className="font-mono">[normal]</code>. Reactions are spoken
          approximations, not recorded laughter. Hindi numbers, ₹ and times are spelled out automatically.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <button type="submit" disabled={busy || !text.trim()} className="inline-flex items-center gap-2 rounded-lg bg-sindoor px-5 py-2.5 font-medium text-paper hover:bg-sindoor-2 disabled:opacity-60">
            <IconPlay /> {busy ? "Synthesising..." : "Generate"}
          </button>
          {busy && (
            <span className="text-sm text-muted">
              {model === "boli-expressive-1" || model === "boli-global-1"
                ? "Natural voice on CPU: 30-60 seconds per sentence."
                : "A few seconds per sentence."}
            </span>
          )}
        </div>
        {error && <p role="alert" className="text-sm text-sindoor">{error}</p>}
      </form>

      <div className="space-y-5">
        <label className="block text-sm font-medium">
          Model
          <select value={model} onChange={(e) => setModel(e.target.value)} className={input}>
            <option value="boli-expressive-1">Natural · boli-expressive-1</option>
            <option value="boli-flash-1">Fast · boli-flash-1</option>
            <option value="boli-global-1">World languages · boli-global-1</option>
            <option value="boli-lite-1">Lite English · boli-lite-1</option>
          </select>
          <span className="mt-1 block text-xs font-normal text-muted">
            {MODEL_NOTES[model]}
          </span>
        </label>
        <label className="block text-sm font-medium">
          Voice
          <select value={voice} onChange={(e) => setVoice(e.target.value)} className={input}>
            {VOICES.map((v) => <option key={v.id} value={v.id}>{v.name} · {v.lang}</option>)}
          </select>
        </label>
        <label className="block text-sm font-medium">
          Speed <span className="tnum font-normal text-muted">{speed.toFixed(2)}×</span>
          <input type="range" min={0.5} max={2} step={0.05} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} className="mt-3 block w-full accent-sindoor" />
        </label>
        <label className="block text-sm font-medium">
          Format
          <select value={format} onChange={(e) => setFormat(e.target.value)} className={input}>
            {["mp3", "wav", "opus"].map((f) => <option key={f}>{f}</option>)}
          </select>
        </label>
        <p className="text-sm text-muted">Language is detected from the script.</p>
      </div>

      {clips.length > 0 && (
        <ol className="space-y-4 lg:col-span-2" aria-label="Generated clips">
          {clips.map((c) => (
            <li key={c.url} className="rounded-xl border border-line bg-white/50 p-4">
              <p className="font-display text-lg leading-snug">{c.text}</p>
              <audio controls src={c.url} className="mt-3 w-full" />
              <div className="tnum mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-muted">
                <span>{VOICES.find((v) => v.id === c.voice)?.name}</span>
                <span>{c.meta["x-audio-seconds"]}s</span>
                <span>{c.meta["x-characters-billed"]} credits</span>
                <span className="font-mono">{c.meta["x-provenance-id"]}</span>
                <a href={c.url} download={`boli-${c.meta["x-provenance-id"] || "clip"}.${format}`} className="inline-flex items-center gap-1 font-medium text-ink hover:text-sindoor">
                  <IconDownload /> Download
                </a>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

type Transcript = { text: string; language: string; duration: number; segments: { start: number; end: number; text: string }[] };

function Transcribe() {
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState("");
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Transcript | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);

  async function record() {
    if (recording) {
      recorder.current?.stop();
      return;
    }
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      const chunks: Blob[] = [];
      rec.ondataavailable = (e) => chunks.push(e.data);
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        setRecording(false);
        setFile(new File(chunks, "recording.webm", { type: rec.mimeType || "audio/webm" }));
      };
      recorder.current = rec;
      rec.start();
      setRecording(true);
    } catch {
      setError("Microphone access was blocked. Allow it in your browser, or upload a file instead.");
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setError(null);
    const form = new FormData();
    form.set("file", file);
    form.set("model", "boli-transcribe-1");
    form.set("response_format", "verbose_json");
    if (language) form.set("language", language);
    try {
      const r = await fetch("/api/app/transcribe", { method: "POST", body: form });
      if (!r.ok) return setError(await errorMessage(r));
      setResult((await r.json()) as Transcript);
    } catch {
      setError("Could not reach the transcription engine. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const fmt = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${(s % 60).toFixed(1).padStart(4, "0")}`;
  const srt = result
    ? result.segments
        .map((s, i) => {
          const t = (x: number) => new Date(x * 1000).toISOString().slice(11, 23).replace(".", ",");
          return `${i + 1}\n${t(s.start)} --> ${t(s.end)}\n${s.text}\n`;
        })
        .join("\n")
    : "";

  return (
    <div className="grid gap-10 lg:grid-cols-[1fr_18rem]">
      <form onSubmit={submit} className="space-y-5">
        <div className="rounded-xl border border-dashed border-ink/25 p-6">
          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-ink/25 px-4 py-2.5 font-medium hover:border-ink focus-within:outline-2 focus-within:outline-sindoor">
              <IconUpload /> Choose audio
              <input type="file" accept="audio/*,video/*" className="sr-only" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
            </label>
            <button type="button" onClick={record} className={`inline-flex items-center gap-2 rounded-lg px-4 py-2.5 font-medium ${recording ? "bg-sindoor text-paper" : "border border-ink/25 hover:border-ink"}`}>
              {recording ? <IconStop /> : <IconMic />} {recording ? "Stop recording" : "Record"}
            </button>
          </div>
          <p className="mt-3 text-sm text-muted">
            {file ? `${file.name} · ${(file.size / 1024 / 1024).toFixed(2)} MB` : "mp3, wav, m4a, webm or a video file, up to 25 MB."}
          </p>
        </div>
        <button type="submit" disabled={busy || !file} className="inline-flex items-center gap-2 rounded-lg bg-sindoor px-5 py-2.5 font-medium text-paper hover:bg-sindoor-2 disabled:opacity-60">
          {busy ? "Transcribing..." : "Transcribe"}
        </button>
        {error && <p role="alert" className="text-sm text-sindoor">{error}</p>}
      </form>
      <div className="space-y-5">
        <label className="block text-sm font-medium">
          Language
          <select value={language} onChange={(e) => setLanguage(e.target.value)} className={input}>
            <option value="">Detect automatically</option>
            <option value="hi">Hindi</option>
            <option value="en">English</option>
          </select>
        </label>
        <p className="text-sm text-muted">Model <code className="font-mono text-xs">boli-transcribe-1</code>. Billed per second of audio.</p>
      </div>

      {result && (
        <section className="lg:col-span-2" aria-label="Transcript">
          <div className="flex flex-wrap items-baseline justify-between gap-3">
            <h2 className="font-semibold">Transcript</h2>
            <span className="tnum text-sm text-muted">{result.language} · {result.duration.toFixed(1)}s</span>
          </div>
          <p className="mt-3 font-display text-xl leading-relaxed">{result.text || "No speech detected."}</p>
          {result.segments.length > 0 && (
            <>
              <ol className="tnum mt-6 divide-y divide-line border-y border-line text-sm">
                {result.segments.map((s, i) => (
                  <li key={i} className="grid grid-cols-[7.5rem_1fr] gap-4 py-2.5">
                    <span className="font-mono text-xs text-muted">{fmt(s.start)} – {fmt(s.end)}</span>
                    <span>{s.text}</span>
                  </li>
                ))}
              </ol>
              <a href={`data:text/plain;charset=utf-8,${encodeURIComponent(srt)}`} download="transcript.srt" className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium hover:text-sindoor">
                <IconDownload /> Download SRT
              </a>
            </>
          )}
        </section>
      )}
    </div>
  );
}

const MODEL_NOTES: Record<string, string> = {
  "boli-expressive-1": "Human-like prosody and real emotional intensity. Hindi plus 22 languages. Watermarked.",
  "boli-flash-1": "Near-instant, Hindi and English. Flatter delivery.",
  "boli-global-1": "Natural speech in 10 world languages (English, Chinese, Japanese, Korean, European). No Hindi. Slow on CPU.",
  "boli-lite-1": "Tiny English engine, about a second per sentence. No Hindi.",
};

export function Playground() {
  const [tab, setTab] = useState<"speak" | "transcribe">("speak");
  return (
    <div className="mt-8">
      <div role="tablist" aria-label="Playground mode" className="mb-8 inline-flex rounded-lg bg-paper-2 p-1">
        {(["speak", "transcribe"] as const).map((t) => (
          <button
            key={t}
            role="tab"
            type="button"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={`rounded-md px-4 py-1.5 font-medium capitalize transition-colors ${tab === t ? "bg-paper text-ink shadow-[0_1px_3px_rgb(29_25_19/0.15)]" : "text-muted hover:text-ink"}`}
          >
            {t === "speak" ? "Text to speech" : "Speech to text"}
          </button>
        ))}
      </div>
      <div role="tabpanel">{tab === "speak" ? <Speak /> : <Transcribe />}</div>
    </div>
  );
}
