import { Wordmark } from "@/components/wordmark";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_minmax(26rem,32rem)]">
      <aside className="relative hidden overflow-hidden bg-ink text-paper lg:flex lg:flex-col lg:justify-between lg:p-12">
        <Wordmark className="text-paper" />
        <p className="font-display text-[clamp(5rem,11vw,10rem)] leading-[0.9] text-paper" aria-hidden="true">
          बोलिए<span className="text-sindoor">।</span>
        </p>
        <p className="max-w-[40ch] text-paper/70">
          Speech and transcription for how India actually talks. Your free account comes with 20,000 characters.
        </p>
      </aside>
      <main className="flex flex-col px-6 py-8 sm:px-12">
        <div className="lg:hidden"><Wordmark /></div>
        <div className="my-auto w-full max-w-sm self-center py-12">{children}</div>
      </main>
    </div>
  );
}
