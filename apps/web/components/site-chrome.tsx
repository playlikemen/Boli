import Link from "next/link";
import { REPO_URL } from "@/lib/site";
import { IconGithub } from "./icons";
import { Wordmark } from "./wordmark";

export function SiteHeader({ signedIn }: { signedIn: boolean }) {
  return (
    <header className="mx-auto flex max-w-6xl items-center justify-between gap-6 px-6 py-6">
      <Wordmark />
      <nav className="flex items-center gap-1 text-[0.95rem] sm:gap-2" aria-label="Main">
        <Link href="/docs" className="hidden rounded-md px-3 py-2 text-muted hover:text-ink sm:block">Docs</Link>
        <Link href="/#pricing" className="hidden rounded-md px-3 py-2 text-muted hover:text-ink sm:block">Pricing</Link>
        <Link href="/status" className="hidden rounded-md px-3 py-2 text-muted hover:text-ink md:block">Status</Link>
        <a href={REPO_URL} className="rounded-md p-2 text-muted hover:text-ink" aria-label="Source on GitHub">
          <IconGithub />
        </a>
        {signedIn ? (
          <Link href="/dashboard" className="ml-2 rounded-md bg-ink px-4 py-2 font-medium text-paper hover:bg-ink-2">
            Dashboard
          </Link>
        ) : (
          <>
            <Link href="/sign-in" className="whitespace-nowrap rounded-md px-3 py-2 text-muted hover:text-ink">Sign in</Link>
            <Link href="/sign-up" className="ml-1 whitespace-nowrap rounded-md bg-ink px-4 py-2 font-medium text-paper hover:bg-ink-2">
              <span className="sm:hidden">Get a key</span><span className="hidden sm:inline">Get an API key</span>
            </Link>
          </>
        )}
      </nav>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-6 py-10 text-sm text-muted sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-2">
          <p className="font-display text-2xl text-ink">बोली, आपकी बोली में।</p>
          <p>MIT licensed. Models: Chatterbox Multilingual (MIT), Kokoro-82M (Apache-2.0), Qwen3-TTS (Apache-2.0), Kitten TTS (Apache-2.0), Whisper large-v3-turbo via faster-whisper (MIT).</p>
        </div>
        <nav className="flex gap-5" aria-label="Footer">
          <Link href="/docs" className="hover:text-ink">Docs</Link>
          <Link href="/status" className="hover:text-ink">Status</Link>
          <a href={REPO_URL} className="hover:text-ink">GitHub</a>
        </nav>
      </div>
    </footer>
  );
}
