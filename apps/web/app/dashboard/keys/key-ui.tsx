"use client";

import { useActionState, useState, useTransition } from "react";
import { IconCopy } from "@/components/icons";
import { type CreateState, createKey, revokeKey } from "./actions";

export function CreateKey() {
  const [state, action, pending] = useActionState<CreateState, FormData>(createKey, {});
  const [copied, setCopied] = useState(false);
  return (
    <div>
      <form action={action} className="flex flex-wrap items-end gap-3">
        <label className="text-sm font-medium">
          Key name
          <input
            name="name"
            placeholder="production"
            maxLength={64}
            className="mt-1.5 block w-64 rounded-lg border border-line bg-white/70 px-3 py-2 text-base focus:border-ink focus:outline-none"
          />
        </label>
        <button type="submit" disabled={pending} className="rounded-lg bg-ink px-4 py-2.5 font-medium text-paper hover:bg-ink-2 disabled:opacity-60">
          {pending ? "Creating..." : "Create key"}
        </button>
      </form>
      {state.error && <p role="alert" className="mt-3 text-sm text-sindoor">{state.error}</p>}
      {state.secret && (
        <div role="status" className="mt-6 rounded-xl bg-ink p-5 text-paper">
          <p className="font-medium">Copy “{state.name}” now. It will not be shown again.</p>
          <div className="mt-3 flex items-center gap-2">
            <code className="min-w-0 flex-1 overflow-x-auto whitespace-nowrap rounded-md bg-paper/10 px-3 py-2 font-mono text-sm">{state.secret}</code>
            <button
              type="button"
              onClick={async () => { await navigator.clipboard.writeText(state.secret ?? ""); setCopied(true); }}
              className="inline-flex items-center gap-2 rounded-md bg-paper px-3 py-2 text-sm font-medium text-ink hover:bg-paper-2"
            >
              <IconCopy /> {copied ? "Copied" : "Copy"}
            </button>
          </div>
          <p className="mt-3 text-sm text-paper/65">Store it in an environment variable such as BOLI_API_KEY. We keep only a SHA-256 hash.</p>
        </div>
      )}
    </div>
  );
}

export function RevokeButton({ id, name }: { id: string; name: string }) {
  const [pending, start] = useTransition();
  return (
    <button
      type="button"
      disabled={pending}
      onClick={() => {
        if (confirm(`Revoke “${name}”? Requests using it will fail immediately.`)) start(() => revokeKey(id));
      }}
      className="text-sm font-medium text-sindoor hover:text-sindoor-2 disabled:opacity-60"
    >
      {pending ? "Revoking..." : "Revoke"}
    </button>
  );
}
