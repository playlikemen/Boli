import type { Metadata } from "next";
import { Playground } from "./playground";

export const metadata: Metadata = { title: "Playground - Boli" };

export default function PlaygroundPage() {
  return (
    <>
      <h1 className="text-[1.75rem] font-semibold tracking-[-0.02em]">Playground</h1>
      <p className="mt-2 max-w-[60ch] text-muted">Runs the real API against your credits. Every clip gets a provenance record.</p>
      <Playground />
    </>
  );
}
