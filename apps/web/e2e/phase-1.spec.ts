import { expect, test } from "@playwright/test";

import {
  alert,
  createFolder,
  emailLink,
  folderRow,
  logIn,
  logOut,
  newEmail,
  PASSWORD,
  signUpAndConfirm,
} from "./helpers";

// Phase 1 "Done when", through a real browser (docs/plans/phase-1.md).

test("sign up, confirm by email, manage folders, log out", async ({ page }) => {
  const email = newEmail("journey");

  // Signed out: the folders page sends you to log in.
  await page.goto("/folders");
  await expect(page).toHaveURL(/\/login\?next=%2Ffolders$/);

  // Logging in before confirming the email is refused.
  await page.goto("/signup");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel(/^Password/).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign up" }).click();
  await expect(page.getByText("Check your email")).toBeVisible();
  await logIn(page, email);
  await expect(alert(page)).toHaveText("Confirm your email first: use the link we sent you.");

  // The email link signs you in.
  await page.goto(await emailLink(page, email, "Confirm your prefs account"));
  await expect(page).toHaveURL(/\/folders$/);
  await expect(page.getByText("No folders yet")).toBeVisible();

  // Create, refuse a duplicate, rename, delete.
  await createFolder(page, "Candy");
  await page.getByLabel("New folder name").fill("CANDY");
  await page.getByRole("button", { name: "Create folder" }).click();
  await expect(alert(page)).toHaveText("You already have a folder with that name.");

  await page.getByRole("button", { name: "Rename Candy" }).click();
  await page.getByLabel("New name for Candy").fill("Sweets");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(folderRow(page, "Sweets")).toBeVisible();
  await expect(folderRow(page, "Candy")).toHaveCount(0);

  page.once("dialog", (dialog) => void dialog.accept());
  await page.getByRole("button", { name: "Delete Sweets" }).click();
  await expect(page.getByText("No folders yet")).toBeVisible();

  // Log out: the session is gone.
  await logOut(page);
  await page.goto("/folders");
  await expect(page).toHaveURL(/\/login\?next=%2Ffolders$/);

  // Log back in and land where you were headed.
  await page.goto("/login?next=%2Ffolders");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(PASSWORD);
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page).toHaveURL(/\/folders$/);
});

test("the session cookie is out of reach of page scripts", async ({ page, context }) => {
  await signUpAndConfirm(page, newEmail("cookie"));

  const session = (await context.cookies()).filter((c) => c.name.startsWith("sb-"));
  expect(session.length).toBeGreaterThan(0);
  for (const cookie of session) {
    expect(cookie.httpOnly).toBe(true);
    expect(cookie.sameSite).toBe("Lax");
  }
  expect(await page.evaluate(() => document.cookie)).not.toContain("sb-");
});

test("another user never sees your folders", async ({ browser }) => {
  const alice = await browser.newPage();
  await signUpAndConfirm(alice, newEmail("alice"));
  const secret = `Alice only ${crypto.randomUUID().slice(0, 8)}`;
  await createFolder(alice, secret);

  // Bob uses a separate browser context: separate cookies.
  const bob = await (await browser.newContext()).newPage();
  await signUpAndConfirm(bob, newEmail("bob"));
  await expect(bob.getByText("No folders yet")).toBeVisible();
  await expect(folderRow(bob, secret)).toHaveCount(0);

  // Bob may use the same name: names are unique per user.
  await createFolder(bob, secret);
});

test("forgot password: email link, new password, log in", async ({ page }) => {
  const email = newEmail("reset");
  const newPassword = "a different long passphrase";
  await signUpAndConfirm(page, email);
  await logOut(page);

  await page.goto("/forgot-password");
  await page.getByLabel("Email").fill(email);
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByText("If an account exists for that email")).toBeVisible();

  await page.goto(await emailLink(page, email, "Reset your prefs password"));
  await expect(page).toHaveURL(/\/reset-password$/);
  await page.getByLabel("New password (at least 10 characters)").fill(newPassword);
  await page.getByLabel("Repeat new password").fill(newPassword);
  await page.getByRole("button", { name: "Save password" }).click();
  await expect(page).toHaveURL(/\/folders$/);
  await logOut(page);

  await logIn(page, email, PASSWORD);
  await expect(alert(page)).toHaveText("Email or password is incorrect.");
  await logIn(page, email, newPassword);
  await expect(page).toHaveURL(/\/folders$/);
});

test("forgot password answers the same for an unknown email", async ({ page }) => {
  await page.goto("/forgot-password");
  await page.getByLabel("Email").fill(newEmail("nobody"));
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByText("If an account exists for that email")).toBeVisible();
});

test("a used or bad email link explains itself", async ({ page }) => {
  await page.goto("/auth/confirm?token_hash=not-a-real-token&type=email");
  await expect(page).toHaveURL(/\/login\?error=link$/);
  await expect(alert(page)).toContainText("That link is invalid or has expired");
});
