import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";

import { StatusCard } from "@/components/status-card";
import { API_URL } from "@/lib/api";
import { getApiStatus } from "@/lib/api-status";

async function ApiStatus() {
  // Health is per-request data: wait for a real request before fetching, so
  // nothing in the fetch path (timers, IDs) runs during prerendering.
  await connection();
  const status = await getApiStatus({ baseUrl: API_URL });
  return <StatusCard status={status} />;
}

function StatusSkeleton() {
  return (
    <div
      aria-hidden
      className="h-32 w-full max-w-sm animate-pulse rounded-xl bg-zinc-100 dark:bg-zinc-900"
    />
  );
}

export default function Home() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-8 p-8">
      <div className="text-center">
        <h1 className="text-4xl font-semibold tracking-tight">prefs</h1>
        <p className="mt-2 text-zinc-600 dark:text-zinc-400">
          Photograph it. Rank it. Ask what you like.
        </p>
      </div>
      <nav className="flex gap-4">
        <Link href="/login" className="rounded-md bg-zinc-900 px-4 py-2 font-medium text-white dark:bg-zinc-100 dark:text-zinc-900">
          Log in
        </Link>
        <Link href="/signup" className="rounded-md border border-zinc-300 px-4 py-2 font-medium dark:border-zinc-700">
          Sign up
        </Link>
      </nav>
      {/* The status is fetched per request, so it streams in behind a fallback
          (required by Next.js Cache Components for uncached data). */}
      <Suspense fallback={<StatusSkeleton />}>
        <ApiStatus />
      </Suspense>
    </main>
  );
}
