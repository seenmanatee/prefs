import { connection } from "next/server";
import { Suspense } from "react";

import { StatusCard } from "@/components/status-card";
import { getApiStatus } from "@/lib/api-status";

// Server-only: the browser never sees the API's internal address.
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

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
      {/* The status is fetched per request, so it streams in behind a fallback
          (required by Next.js Cache Components for uncached data). */}
      <Suspense fallback={<StatusSkeleton />}>
        <ApiStatus />
      </Suspense>
    </main>
  );
}
