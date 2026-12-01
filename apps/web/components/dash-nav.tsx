"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { IconDoc, IconGrid, IconKey, IconWave } from "./icons";

const LINKS = [
  { href: "/dashboard", label: "Overview", icon: IconGrid },
  { href: "/dashboard/playground", label: "Playground", icon: IconWave },
  { href: "/dashboard/keys", label: "API keys", icon: IconKey },
  { href: "/docs", label: "Docs", icon: IconDoc },
];

export function DashNav() {
  const path = usePathname();
  return (
    <nav aria-label="Dashboard" className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:pb-0">
      {LINKS.map(({ href, label, icon: Icon }) => {
        const active = href === "/dashboard" ? path === href : path.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            aria-current={active ? "page" : undefined}
            className={`flex items-center gap-3 whitespace-nowrap rounded-md px-3 py-2 text-[0.95rem] transition-colors ${
              active ? "bg-paper/10 text-paper" : "text-paper/65 hover:bg-paper/5 hover:text-paper"
            }`}
          >
            <Icon className={active ? "text-haldi" : ""} />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
