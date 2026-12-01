"use server";

import { revalidatePath } from "next/cache";
import { control } from "@/lib/control";

export type CreateState = { secret?: string; name?: string; error?: string };

export async function createKey(_: CreateState, form: FormData): Promise<CreateState> {
  const name = String(form.get("name") ?? "").trim() || "default";
  try {
    const k = await control<{ id: string; name: string; secret: string }>("/internal/keys", {
      method: "POST",
      body: JSON.stringify({ name: name.slice(0, 64) }),
    });
    revalidatePath("/dashboard/keys");
    return { secret: k.secret, name: k.name };
  } catch (e) {
    return { error: e instanceof Error ? e.message : "Could not create the key." };
  }
}

export async function revokeKey(id: string): Promise<void> {
  await control(`/internal/keys/${encodeURIComponent(id)}`, { method: "DELETE" });
  revalidatePath("/dashboard/keys");
}
