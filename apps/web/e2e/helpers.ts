import { expect, type Page } from "@playwright/test";

const MAILPIT = process.env.MAILPIT_URL ?? "http://127.0.0.1:55324";
// Same default as playwright.config.ts.
const WEB_HOST = `127.0.0.1:${process.env.E2E_WEB_PORT ?? 3000}`;

/** A fresh address per test, so tests never share accounts. */
export function newEmail(label: string): string {
  return `e2e-${label}-${crypto.randomUUID()}@example.test`;
}

export const PASSWORD = "e2e passphrase long enough";

type MailpitSearch = { messages: { ID: string; Subject: string }[] };

/**
 * The link in the newest email to `to` whose subject contains `subject`,
 * moved onto this test run's web server (emails point at the site URL).
 */
export async function emailLink(page: Page, to: string, subject: string): Promise<string> {
  let id: string | undefined;
  await expect
    .poll(
      async () => {
        const res = await page.request.get(`${MAILPIT}/api/v1/search`, {
          params: { query: `to:"${to}" subject:"${subject}"` },
        });
        const body = (await res.json()) as MailpitSearch;
        id = body.messages[0]?.ID;
        return id;
      },
      { message: `email "${subject}" to ${to}`, timeout: 15_000 },
    )
    .toBeTruthy();

  const message = (await (await page.request.get(`${MAILPIT}/api/v1/message/${id}`)).json()) as {
    HTML: string;
  };
  const href = /href="([^"]+)"/.exec(message.HTML)?.[1];
  if (!href) throw new Error(`No link in email "${subject}" to ${to}`);
  const link = new URL(href.replaceAll("&amp;", "&"));
  link.host = WEB_HOST;
  return link.toString();
}

export async function signUpAndConfirm(page: Page, email: string): Promise<void> {
  await page.goto("/signup");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel(/^Password/).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign up" }).click();
  await expect(page.getByText("Check your email for a link to finish signing up.")).toBeVisible();

  await page.goto(await emailLink(page, email, "Confirm your prefs account"));
  await expect(page).toHaveURL(/\/folders$/);
  await expect(page.getByText(`Signed in as ${email}`)).toBeVisible();
}

export async function logIn(page: Page, email: string, password = PASSWORD): Promise<void> {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Log in" }).click();
}

export async function logOut(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Log out" }).click();
  await expect(page).toHaveURL(/\/login$/);
}

/** The page's own alert (Next.js also renders an empty route announcer with role=alert). */
export function alert(page: Page) {
  return page.getByRole("alert").filter({ hasText: /\S/ });
}

/** A folder row, found by its Rename button (the name alone also appears in button labels). */
export function folderRow(page: Page, name: string) {
  return page.getByRole("button", { name: `Rename ${name}`, exact: true });
}

export async function createFolder(page: Page, name: string): Promise<void> {
  await page.getByLabel("New folder name").fill(name);
  await page.getByRole("button", { name: "Create folder" }).click();
  await expect(folderRow(page, name)).toBeVisible();
}
