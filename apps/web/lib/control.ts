import "server-only";
import { createHmac } from "node:crypto";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { auth } from "./auth";

// apps/web -> control-api: 60-second HS256 token (PRD section 7.4). Never sent to the browser.
function b64url(input: Buffer | string): string {
  return Buffer.from(input).toString("base64url");
}

function internalToken(user: { id: string; email: string; name: string; emailVerified: boolean }): string {
  const now = Math.floor(Date.now() / 1000);
  const header = b64url(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const payload = b64url(
    JSON.stringify({
      sub: user.id,
      email: user.email,
      name: user.name,
      email_verified: user.emailVerified,
      aud: "boli-control",
      iat: now,
      exp: now + 60,
    }),
  );
  const sig = createHmac("sha256", process.env.INTERNAL_JWT_SECRET ?? "").update(`${header}.${payload}`).digest();
  return `${header}.${payload}.${b64url(sig)}`;
}

export type Me = { user_id: string; role: string; org: { id: string; name: string; plan: string; status: string } };

export async function requireSession() {
  const session = await auth.api.getSession({ headers: await headers() });
  if (!session) redirect("/sign-in");
  return session;
}

export async function control<T>(path: string, init?: RequestInit): Promise<T> {
  const session = await requireSession();
  const r = await fetch(`${process.env.CONTROL_API_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      Authorization: `Bearer ${internalToken(session.user)}`,
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
  if (!r.ok) {
    const body = (await r.json().catch(() => ({}))) as { detail?: string };
    throw new Error(body.detail ?? `control-api ${r.status}`);
  }
  return (await r.json()) as T;
}

export async function getMe(): Promise<Me> {
  return control<Me>("/internal/me", { method: "POST" });
}
