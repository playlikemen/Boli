import type { Metadata } from "next";
import Studio from "./studio";

export const metadata: Metadata = { title: "Studio - Boli" };

export default function StudioPage() {
  return (
    <section className="max-w-2xl py-10">
      <h1 className="text-3xl font-semibold tracking-tight">Studio</h1>
      <p className="mt-2 text-sm text-muted">Public demo, up to 500 characters. Runs the real API, billing and provenance path.</p>
      <Studio />
    </section>
  );
}
