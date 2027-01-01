import { getMe } from "@prefs/api-client";
import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { logOutAction } from "@/app/auth/actions";
import { apiAsCurrentUser } from "@/lib/api";

export const metadata: Metadata = { title: "Folders · prefs" };

async function SignedInAs() {
  const client = await apiAsCurrentUser();
  const { data, response } = await getMe({ client });
  if (response?.status === 401) redirect("/login");
  if (!data) throw new Error(`GET /v1/me failed: ${response?.status ?? "API unreachable"}`);
  return <p className="text-zinc-600 dark:text-zinc-400">Signed in as {data.email}</p>;
}

export default function FoldersPage() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 p-8">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight">Your folders</h1>
        <form action={logOutAction}>
          <button type="submit" className="text-sm underline">
            Log out
          </button>
        </form>
      </header>
      <Suspense fallback={<p className="text-zinc-500">Loading…</p>}>
        <SignedInAs />
      </Suspense>
    </main>
  );
}
