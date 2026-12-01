import type { Metadata } from "next";
import { control } from "@/lib/control";
import { API_BASE } from "@/lib/site";
import { CreateKey, RevokeButton } from "./key-ui";

export const metadata: Metadata = { title: "API keys - Boli" };

type Key = { id: string; name: string; key_prefix: string; scopes: string[]; last_used_at: string | null; revoked_at: string | null; created_at: string };

const when = (s: string | null) => (s ? new Date(s).toLocaleDateString("en-IN", { dateStyle: "medium" }) : "Never");

export default async function KeysPage() {
  const { data } = await control<{ data: Key[] }>("/internal/keys");
  return (
    <>
      <h1 className="text-[1.75rem] font-semibold tracking-[-0.02em]">API keys</h1>
      <p className="mt-2 max-w-[60ch] text-muted">
        Keys authenticate calls to <code className="font-mono text-[0.85rem]">{API_BASE}/v1</code>. Each one can speak, transcribe and read usage.
      </p>
      <div className="mt-8"><CreateKey /></div>

      <div className="mt-12 overflow-x-auto">
        <table className="tnum w-full min-w-[36rem] text-left text-sm">
          <thead className="border-b border-ink/20 text-muted">
            <tr>
              {["Name", "Key", "Created", "Last used", ""].map((h, i) => (
                <th key={i} scope="col" className="py-2 pr-4 font-medium">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {data.length === 0 && (
              <tr><td colSpan={5} className="py-8 text-muted">No keys yet. Create one above to call the API.</td></tr>
            )}
            {data.map((k) => (
              <tr key={k.id} className={k.revoked_at ? "text-muted" : ""}>
                <td className="py-3 pr-4 font-medium">{k.name}</td>
                <td className="py-3 pr-4 font-mono text-xs">{k.key_prefix}…</td>
                <td className="py-3 pr-4">{when(k.created_at)}</td>
                <td className="py-3 pr-4">{when(k.last_used_at)}</td>
                <td className="py-3 text-right">
                  {k.revoked_at ? <span>Revoked {when(k.revoked_at)}</span> : <RevokeButton id={k.id} name={k.name} />}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
