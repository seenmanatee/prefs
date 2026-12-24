export type CheckStatus = "ok" | "error";

export type ApiStatus =
  | { state: "up"; checks: Record<string, CheckStatus> }
  | { state: "degraded"; checks: Record<string, CheckStatus> }
  | { state: "down" };

export async function getApiStatus(_options: {
  baseUrl: string;
  fetch?: typeof globalThis.fetch;
}): Promise<ApiStatus> {
  throw new Error("not implemented");
}
