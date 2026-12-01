import Link from "next/link";

export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <Link href="/" className={`group inline-flex items-baseline gap-2 ${className}`} aria-label="Boli home">
      <span className="font-display text-[1.6rem] leading-none">बोली</span>
      <span className="text-[0.95rem] font-semibold tracking-tight">boli</span>
      <span className="size-1.5 translate-y-[-2px] rounded-full bg-sindoor transition-transform duration-300 group-hover:scale-150" />
    </Link>
  );
}
