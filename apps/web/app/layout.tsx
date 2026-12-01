import type { Metadata } from "next";
import { Hind, JetBrains_Mono, Tiro_Devanagari_Hindi } from "next/font/google";
import "./globals.css";

const tiro = Tiro_Devanagari_Hindi({ weight: "400", subsets: ["devanagari", "latin"], variable: "--font-tiro", style: ["normal", "italic"] });
const hind = Hind({ weight: ["400", "500", "600"], subsets: ["devanagari", "latin"], variable: "--font-hind" });
const jbm = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jbm" });

export const metadata: Metadata = {
  title: "Boli - voice APIs that speak Hinglish",
  description:
    "Open-source text-to-speech and speech-to-text for Hindi, Hinglish and English, with provenance records and AI disclosure on every clip.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${tiro.variable} ${hind.variable} ${jbm.variable}`}>
      <body className="min-h-screen font-sans text-[16px] antialiased">{children}</body>
    </html>
  );
}
