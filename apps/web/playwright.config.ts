import { defineConfig, devices } from "@playwright/test";

/**
 * End-to-end journeys against the real stack: local Supabase (Auth, Postgres,
 * Mailpit), the API and this web app. Run with `make e2e` (needs
 * `make services migrate` first), which also loads the repo's .env.
 *
 * E2E_WEB_PORT picks the web port (default 3000). Email links always point at
 * the configured site URL, so the tests rewrite them onto this port.
 */
const webPort = Number(process.env.E2E_WEB_PORT ?? 3000);
const apiPort = Number(process.env.E2E_API_PORT ?? 8000);
const baseURL = `http://127.0.0.1:${webPort}`;

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: { baseURL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      name: "api",
      command: `uv run --directory ../api uvicorn prefs.main:create_app --factory --host 127.0.0.1 --port ${apiPort}`,
      url: `http://127.0.0.1:${apiPort}/health`,
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
    {
      name: "web",
      command: `pnpm exec next dev --hostname 127.0.0.1 --port ${webPort}`,
      url: baseURL,
      env: { API_URL: `http://127.0.0.1:${apiPort}` },
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
