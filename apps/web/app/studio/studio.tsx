"use client";

import { useState } from "react";
import { MODELS, VOICES } from "@/lib/site";

type Clip = { url: string; text: string; provenance: string; billed: string; seconds: string };

export default function Studio() {
  const [text, setText] = useState("नमस्ते, आज का lesson शुरू करें।");
  const [model, setModel] = useState<string>(MODELS[0].id);
  const [voice, setVoice] = useState<string>(VOICES[0].id);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [clips, setClips] = useState<Clip[]>([]);

  async function generate(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await fetch("/api/speech", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model, voice, input: text }),
      });
      if (!r.ok) {
        const j = (await r.json().catch(() => null)) as { error?: { message?: string } } | null;
        setError(j?.error?.message ?? `Request failed (${r.status}).`);
        return;
      }
      const url = URL.createObjectURL(await r.blob());
      setClips((c) => [
        {
          url,
          text,
          provenance: r.headers.get("x-provenance-id") ?? "",
          billed: r.headers.get("x-characters-billed") ?? "",
          seconds: r.headers.get("x-audio-seconds") ?? "",
        },
        ...c,
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <form onSubmit={generate} className="mt-6 space-y-4">
        <label className="block">
          <span className="text-sm font-medium">Text</span>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={500}
            rows={5}
            className="mt-1 w-full rounded-md border border-ink/20 bg-white p-3 text-base"
          />
          <span className="text-xs text-muted">{text.length}/500</span>
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="text-sm font-medium">Model</span>
            <select value={model} onChange={(e) => setModel(e.target.value)} className="mt-1 w-full rounded-md border border-ink/20 bg-white p-2">
              {MODELS.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="text-sm font-medium">Voice</span>
            <select value={voice} onChange={(e) => setVoice(e.target.value)} className="mt-1 w-full rounded-md border border-ink/20 bg-white p-2">
              {VOICES.map((v) => <option key={v.id} value={v.id}>{v.name}</option>)}
            </select>
          </label>
        </div>
        <button
          type="submit"
          disabled={busy || text.trim().length === 0}
          className="rounded-md bg-ink px-5 py-2.5 text-sm font-medium text-paper hover:bg-ink/85 disabled:opacity-50"
        >
          {busy ? "Generating..." : "Generate"}
        </button>
        {error && <p role="alert" className="text-sm text-saffron">{error}</p>}
      </form>

      {clips.length > 0 && (
        <ul className="mt-10 space-y-6" aria-label="History">
          {clips.map((c) => (
            <li key={c.url} className="rounded-lg border border-ink/10 bg-white p-4">
              <p className="text-sm">{c.text}</p>
              <audio controls src={c.url} className="mt-3 w-full" />
              <div className="mt-2 flex flex-wrap gap-x-4 text-xs text-muted">
                <span>{c.seconds}s</span>
                <span>{c.billed} credits</span>
                <span className="font-mono">{c.provenance}</span>
                <a href={c.url} download="boli.mp3" className="underline">Download</a>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
