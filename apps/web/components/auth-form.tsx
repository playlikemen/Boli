"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { authClient } from "@/lib/auth-client";

const field =
  "mt-1.5 block w-full rounded-lg border border-line bg-white/70 px-3.5 py-2.5 text-base placeholder:text-muted/70 focus:border-ink focus:outline-none";

export function AuthForm({ mode }: { mode: "sign-in" | "sign-up" }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const signUp = mode === "sign-up";

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const f = new FormData(e.currentTarget);
    const email = String(f.get("email"));
    const password = String(f.get("password"));
    const res = signUp
      ? await authClient.signUp.email({ email, password, name: String(f.get("name") || email.split("@")[0]) })
      : await authClient.signIn.email({ email, password });
    setBusy(false);
    if (res.error) {
      setError(res.error.message ?? "Something went wrong. Try again.");
      return;
    }
    router.push("/dashboard");
    router.refresh();
  }

  return (
    <>
      <h1 className="text-[1.75rem] font-semibold tracking-[-0.02em]">{signUp ? "Create your account" : "Welcome back"}</h1>
      <p className="mt-2 text-muted">
        {signUp ? "Free plan, no card. You will get an API key in the next step." : "Sign in to your keys, usage and playground."}
      </p>
      <form onSubmit={onSubmit} className="mt-8 space-y-5">
        {signUp && (
          <label className="block text-sm font-medium">
            Name
            <input name="name" autoComplete="name" className={field} placeholder="Priya Sharma" />
          </label>
        )}
        <label className="block text-sm font-medium">
          Email
          <input name="email" type="email" required autoComplete="email" className={field} placeholder="you@example.com" />
        </label>
        <label className="block text-sm font-medium">
          Password
          <input
            name="password"
            type="password"
            required
            minLength={10}
            autoComplete={signUp ? "new-password" : "current-password"}
            className={field}
          />
          {signUp && <span className="mt-1 block text-xs font-normal text-muted">At least 10 characters.</span>}
        </label>
        {error && <p role="alert" className="text-sm text-sindoor">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-ink py-3 font-medium text-paper transition-colors hover:bg-ink-2 disabled:opacity-60"
        >
          {busy ? (signUp ? "Creating account..." : "Signing in...") : signUp ? "Create account" : "Sign in"}
        </button>
      </form>
      <p className="mt-8 text-sm text-muted">
        {signUp ? "Already have an account? " : "New to Boli? "}
        <Link href={signUp ? "/sign-in" : "/sign-up"} className="font-medium text-ink underline decoration-line hover:decoration-ink">
          {signUp ? "Sign in" : "Create an account"}
        </Link>
      </p>
    </>
  );
}
