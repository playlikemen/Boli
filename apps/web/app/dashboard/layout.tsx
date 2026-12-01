import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { DashNav } from "@/components/dash-nav";
import { SignOut } from "@/components/sign-out";
import { Wordmark } from "@/components/wordmark";
import { auth } from "@/lib/auth";
import { getMe } from "@/lib/control";

export const dynamic = "force-dynamic";

export default async function DashboardLayout({ children }: { children: React.ReactNode }) {
  const session = await auth.api.getSession({ headers: await headers() });
  if (!session) redirect("/sign-in");
  const me = await getMe();
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[15rem_1fr]">
      <aside className="flex flex-col bg-ink text-paper lg:sticky lg:top-0 lg:h-screen">
        <div className="flex items-center justify-between px-5 py-5 lg:block">
          <Wordmark className="text-paper" />
          <p className="hidden text-xs text-paper/60 lg:mt-1 lg:block">{me.org.name} · {me.org.plan} plan</p>
        </div>
        <DashNav />
        <div className="mt-auto hidden border-t border-paper/10 px-5 py-4 lg:block">
          <p className="truncate text-sm text-paper/80" title={session.user.email}>{session.user.email}</p>
          <SignOut />
        </div>
      </aside>
      <div className="min-w-0">
        <div className="flex items-center justify-end gap-4 border-b border-line px-6 py-3 lg:hidden">
          <span className="truncate text-sm text-muted">{session.user.email}</span>
          <SignOut tone="light" />
        </div>
        <main className="mx-auto max-w-5xl px-6 py-10 lg:px-10">{children}</main>
      </div>
    </div>
  );
}
