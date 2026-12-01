"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { authClient } from "@/lib/auth-client";
import { IconOut } from "./icons";

export function SignOut({ tone = "dark" }: { tone?: "dark" | "light" }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  return (
    <button
      type="button"
      disabled={busy}
      onClick={async () => {
        setBusy(true);
        await authClient.signOut();
        router.push("/");
        router.refresh();
      }}
      className={`mt-1 inline-flex items-center gap-2 text-sm ${tone === "dark" ? "text-paper/60 hover:text-paper" : "text-muted hover:text-ink"}`}
    >
      <IconOut /> {busy ? "Signing out..." : "Sign out"}
    </button>
  );
}
