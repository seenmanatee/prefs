import { createClient, createConfig, getReadiness, type CheckStatus } from "@prefs/api-client";

export type { CheckStatus };

export type ApiStatus =
  | { state: "up"; checks: Record<string, CheckStatus> }
  | { state: "degraded"; checks: Record<string, CheckStatus> }
  | { state: "down" };

type Checks = Record<string, CheckStatus>;

function isChecks(value: unknown): value is Checks {
  return (
    typeof value === "object" &&
    value !== null &&
    Object.values(value).every((v) => v === "ok" || v === "error")
  );
}

/**
 * Ask the API whether it can serve traffic.
 *
 * Never throws: an unreachable or misbehaving API is a status to show, not a
 * crash. `fetch` is injectable so tests need no network.
 */
export async function getApiStatus(options: {
  baseUrl: string;
  fetch?: typeof globalThis.fetch;
}): Promise<ApiStatus> {
  const client = createClient(createConfig({ baseUrl: options.baseUrl, fetch: options.fetch }));

  try {
    const { data, error, response } = await getReadiness({ client, cache: "no-store" });

    if (data) {
      return { state: "up", checks: data.checks };
    }
    if (response?.status === 503 && error && isChecks(error.checks)) {
      return { state: "degraded", checks: error.checks };
    }
    return { state: "down" };
  } catch {
    return { state: "down" };
  }
}
