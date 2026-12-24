import { describe, expect, it, vi } from "vitest";

import { getApiStatus } from "./api-status";

const BASE_URL = "http://api.test";

function jsonResponse(status: number, body: unknown, contentType = "application/json") {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": contentType },
  });
}

describe("getApiStatus", () => {
  it("calls the readiness endpoint on the configured API", async () => {
    const fetch = vi.fn(async () =>
      jsonResponse(200, { status: "ok", checks: { postgres: "ok", redis: "ok" } }),
    );

    await getApiStatus({ baseUrl: BASE_URL, fetch });

    expect(fetch).toHaveBeenCalledOnce();
    const request = fetch.mock.calls[0]?.at(0) as unknown as Request;
    expect(request.url).toBe(`${BASE_URL}/health/ready`);
  });

  it("reports up with each check when the API is ready", async () => {
    const fetch = async () =>
      jsonResponse(200, { status: "ok", checks: { postgres: "ok", redis: "ok" } });

    const status = await getApiStatus({ baseUrl: BASE_URL, fetch });

    expect(status).toEqual({ state: "up", checks: { postgres: "ok", redis: "ok" } });
  });

  it("reports degraded with the failing checks on a 503 problem response", async () => {
    const fetch = async () =>
      jsonResponse(
        503,
        {
          type: "about:blank",
          title: "Service Unavailable",
          status: 503,
          checks: { postgres: "ok", redis: "error" },
        },
        "application/problem+json",
      );

    const status = await getApiStatus({ baseUrl: BASE_URL, fetch });

    expect(status).toEqual({ state: "degraded", checks: { postgres: "ok", redis: "error" } });
  });

  it("reports down when the API cannot be reached", async () => {
    const fetch = async (): Promise<Response> => {
      throw new TypeError("fetch failed");
    };

    const status = await getApiStatus({ baseUrl: BASE_URL, fetch });

    expect(status).toEqual({ state: "down" });
  });

  it("reports down on an unexpected response", async () => {
    const fetch = async () =>
      new Response("<html>bad gateway</html>", {
        status: 502,
        headers: { "content-type": "text/html" },
      });

    const status = await getApiStatus({ baseUrl: BASE_URL, fetch });

    expect(status).toEqual({ state: "down" });
  });
});
