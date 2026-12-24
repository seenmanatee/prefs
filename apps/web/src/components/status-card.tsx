import type { ApiStatus } from "@/lib/api-status";

const HEADINGS: Record<ApiStatus["state"], string> = {
  up: "API is up",
  degraded: "API is degraded",
  down: "API is unreachable",
};

const DOT: Record<ApiStatus["state"], string> = {
  up: "bg-emerald-500",
  degraded: "bg-amber-500",
  down: "bg-red-500",
};

export function StatusCard({ status }: { status: ApiStatus }) {
  return (
    <section
      role="status"
      className="w-full max-w-sm rounded-xl border border-zinc-200 bg-white p-6 shadow-sm dark:border-zinc-800 dark:bg-zinc-950"
    >
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <span aria-hidden className={`size-2.5 rounded-full ${DOT[status.state]}`} />
        {HEADINGS[status.state]}
      </h2>

      {status.state === "down" ? (
        <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-400">
          Start it with <code className="font-mono">make dev</code> and reload.
        </p>
      ) : (
        <dl className="mt-4 grid grid-cols-[1fr_auto] gap-x-6 gap-y-1 text-sm">
          {Object.entries(status.checks).map(([name, value]) => (
            <div key={name} className="contents">
              <dt className="font-mono text-zinc-600 dark:text-zinc-400">{name}</dt>
              <dd className={value === "ok" ? "text-emerald-600" : "text-red-600"}>{value}</dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}
