import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Boli - voice infrastructure for Indian languages",
  description:
    "One API for Hindi, Hinglish and Indic text-to-speech, with consent records, provenance metadata and AI disclosure built into every generation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen font-sans antialiased">
        <header className="mx-auto flex max-w-5xl items-center justify-between px-6 py-5">
          <Link href="/" className="text-xl font-semibold tracking-tight">
            boli<span className="text-saffron">.</span>
          </Link>
          <nav className="flex gap-6 text-sm text-muted">
            <Link href="/docs" className="hover:text-ink">Docs</Link>
            <Link href="/studio" className="hover:text-ink">Studio</Link>
            <Link href="/status" className="hover:text-ink">Status</Link>
          </nav>
        </header>
        <main className="mx-auto max-w-5xl px-6 pb-24">{children}</main>
        <footer className="mx-auto max-w-5xl border-t border-ink/10 px-6 py-8 text-xs text-muted">
          Preview build. Audio is a placeholder tone from a mock worker until GPU engines ship (milestone M0).
        </footer>
      </body>
    </html>
  );
}
