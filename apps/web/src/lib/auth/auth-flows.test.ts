import { describe, expect, it, vi } from "vitest";

import {
  confirmEmailLink,
  logIn,
  requestPasswordReset,
  signUp,
  updatePassword,
  type AuthClient,
} from "./auth-flows";

const ok = { error: null };
const fail = (code: string, message = `raw ${code} message from Supabase`) => ({
  error: { code, message },
});

function fakeAuth(overrides: Partial<AuthClient> = {}): AuthClient {
  return {
    signUp: vi.fn().mockResolvedValue(ok),
    signInWithPassword: vi.fn().mockResolvedValue(ok),
    resetPasswordForEmail: vi.fn().mockResolvedValue(ok),
    updateUser: vi.fn().mockResolvedValue(ok),
    verifyOtp: vi.fn().mockResolvedValue(ok),
    ...overrides,
  };
}

function form(fields: Record<string, string>): FormData {
  const data = new FormData();
  for (const [key, value] of Object.entries(fields)) data.set(key, value);
  return data;
}

const GOOD = { email: "ada@example.test", password: "correct horse battery" };

describe("signUp", () => {
  it("sends trimmed, lowercased email to Supabase and asks the user to check email", async () => {
    const auth = fakeAuth();

    const result = await signUp(auth, form({ ...GOOD, email: "  Ada@Example.TEST " }));

    expect(auth.signUp).toHaveBeenCalledWith({ email: "ada@example.test", password: GOOD.password });
    expect(result).toEqual({
      status: "success",
      message: "Check your email for a link to finish signing up.",
    });
  });

  it("never reveals whether the email already has an account", async () => {
    const fresh = await signUp(fakeAuth(), form(GOOD));
    const taken = await signUp(
      fakeAuth({ signUp: vi.fn().mockResolvedValue(fail("user_already_exists")) }),
      form(GOOD),
    );

    expect(taken).toEqual(fresh);
  });

  it.each([
    [{ email: "not-an-email" }, "email", "Enter a valid email address."],
    [{ email: "" }, "email", "Enter a valid email address."],
    [{ password: "nine-char" }, "password", "Use at least 10 characters."],
    [{ password: "x".repeat(73) }, "password", "Use at most 72 characters."],
  ])("rejects %o before calling Supabase", async (override, field, message) => {
    const auth = fakeAuth();

    const result = await signUp(auth, form({ ...GOOD, ...override }));

    expect(auth.signUp).not.toHaveBeenCalled();
    expect(result).toMatchObject({ status: "error", fieldErrors: { [field]: message } });
  });

  it("counts password length in bytes for the 72 limit (bcrypt)", async () => {
    // 25 three-byte characters = 75 bytes.
    const result = await signUp(fakeAuth(), form({ ...GOOD, password: "€".repeat(25) }));

    expect(result).toMatchObject({ fieldErrors: { password: "Use at most 72 characters." } });
  });

  it("explains a weak password on the password field", async () => {
    const auth = fakeAuth({ signUp: vi.fn().mockResolvedValue(fail("weak_password")) });

    const result = await signUp(auth, form(GOOD));

    expect(result).toMatchObject({
      status: "error",
      fieldErrors: { password: "Choose a stronger password." },
    });
  });

  it("says when to retry after a rate limit", async () => {
    const auth = fakeAuth({
      signUp: vi.fn().mockResolvedValue(fail("over_email_send_rate_limit")),
    });

    const result = await signUp(auth, form(GOOD));

    expect(result).toMatchObject({
      status: "error",
      message: "Too many attempts. Wait a minute and try again.",
    });
  });

  it("never shows raw Supabase error text", async () => {
    const auth = fakeAuth({ signUp: vi.fn().mockResolvedValue(fail("unexpected_failure")) });

    const result = await signUp(auth, form(GOOD));

    expect(result).toMatchObject({ status: "error", message: "Something went wrong. Try again." });
  });

  it("treats a thrown network error like any other failure", async () => {
    const auth = fakeAuth({ signUp: vi.fn().mockRejectedValue(new TypeError("fetch failed")) });

    const result = await signUp(auth, form(GOOD));

    expect(result).toMatchObject({ status: "error", message: "Something went wrong. Try again." });
  });
});

describe("keeping the typed email after a failed submit", () => {
  // React resets a form after its action runs; the page refills the email
  // from the state, so only the password has to be typed again.
  it.each([
    ["signUp", () => signUp(fakeAuth(), form({ ...GOOD, password: "short" }))],
    [
      "logIn",
      () =>
        logIn(
          fakeAuth({ signInWithPassword: vi.fn().mockResolvedValue(fail("invalid_credentials")) }),
          form({ ...GOOD, email: " Ada@Example.test" }),
        ),
    ],
  ])("%s returns the email as typed", async (_name, run) => {
    const result = await run();

    expect(result).toMatchObject({ status: "error", values: { email: expect.stringMatching(/ada@example.test/i) } });
  });

  it("never returns the password", async () => {
    const result = await signUp(fakeAuth(), form({ ...GOOD, email: "bad" }));

    expect(JSON.stringify(result)).not.toContain(GOOD.password);
  });
});

describe("logIn", () => {
  it("returns ok on success", async () => {
    const auth = fakeAuth();

    const result = await logIn(auth, form(GOOD));

    expect(auth.signInWithPassword).toHaveBeenCalledWith({
      email: GOOD.email,
      password: GOOD.password,
    });
    expect(result).toEqual({ status: "ok" });
  });

  it("gives one generic message for a wrong password and an unknown email", async () => {
    const auth = fakeAuth({
      signInWithPassword: vi.fn().mockResolvedValue(fail("invalid_credentials")),
    });

    const result = await logIn(auth, form(GOOD));

    expect(result).toMatchObject({ status: "error", message: "Email or password is incorrect." });
  });

  it("does not apply the sign-up password rule (old accounts may be shorter)", async () => {
    const auth = fakeAuth();

    await logIn(auth, form({ ...GOOD, password: "short" }));

    expect(auth.signInWithPassword).toHaveBeenCalled();
  });

  it("requires both fields", async () => {
    const result = await logIn(fakeAuth(), form({ email: "", password: "" }));

    expect(result).toMatchObject({
      status: "error",
      fieldErrors: { email: "Enter a valid email address.", password: "Enter your password." },
    });
  });

  it("tells a user with the right password to confirm their email", async () => {
    const auth = fakeAuth({
      signInWithPassword: vi.fn().mockResolvedValue(fail("email_not_confirmed")),
    });

    const result = await logIn(auth, form(GOOD));

    expect(result).toMatchObject({
      status: "error",
      message: "Confirm your email first: use the link we sent you.",
    });
  });
});

describe("requestPasswordReset", () => {
  const SENT = {
    status: "success",
    message: "If an account exists for that email, we sent a link to reset the password.",
  };

  it("says the same thing whether or not the account exists", async () => {
    const found = await requestPasswordReset(fakeAuth(), form({ email: GOOD.email }));
    const missing = await requestPasswordReset(
      fakeAuth({ resetPasswordForEmail: vi.fn().mockResolvedValue(fail("user_not_found")) }),
      form({ email: GOOD.email }),
    );

    expect(found).toEqual(SENT);
    expect(missing).toEqual(SENT);
  });

  it("validates the email first", async () => {
    const auth = fakeAuth();

    const result = await requestPasswordReset(auth, form({ email: "nope" }));

    expect(auth.resetPasswordForEmail).not.toHaveBeenCalled();
    expect(result).toMatchObject({ fieldErrors: { email: "Enter a valid email address." } });
  });
});

describe("updatePassword", () => {
  const NEW = { password: "a brand new passphrase", confirm: "a brand new passphrase" };

  it("updates the password", async () => {
    const auth = fakeAuth();

    const result = await updatePassword(auth, form(NEW));

    expect(auth.updateUser).toHaveBeenCalledWith({ password: NEW.password });
    expect(result).toEqual({ status: "ok" });
  });

  it("requires the two passwords to match", async () => {
    const auth = fakeAuth();

    const result = await updatePassword(auth, form({ ...NEW, confirm: "something else!!" }));

    expect(auth.updateUser).not.toHaveBeenCalled();
    expect(result).toMatchObject({ fieldErrors: { confirm: "The passwords don't match." } });
  });

  it("applies the sign-up password rule", async () => {
    const result = await updatePassword(fakeAuth(), form({ password: "short", confirm: "short" }));

    expect(result).toMatchObject({ fieldErrors: { password: "Use at least 10 characters." } });
  });

  it("rejects reusing the current password", async () => {
    const auth = fakeAuth({ updateUser: vi.fn().mockResolvedValue(fail("same_password")) });

    const result = await updatePassword(auth, form(NEW));

    expect(result).toMatchObject({
      fieldErrors: { password: "Choose a different password from your current one." },
    });
  });

  it("asks for a new link when the reset session is gone", async () => {
    const auth = fakeAuth({ updateUser: vi.fn().mockResolvedValue(fail("session_not_found")) });

    const result = await updatePassword(auth, form(NEW));

    expect(result).toEqual({
      status: "error",
      message: "Your reset link has expired. Ask for a new one.",
    });
  });
});

describe("confirmEmailLink", () => {
  const params = (query: string) => new URLSearchParams(query);

  it.each([
    ["email", "/folders"],
    ["email_change", "/folders"],
    ["recovery", "/reset-password"],
  ])("verifies a %s link and continues to %s", async (type, destination) => {
    const auth = fakeAuth();

    const next = await confirmEmailLink(auth, params(`token_hash=abc123&type=${type}`));

    expect(auth.verifyOtp).toHaveBeenCalledWith({ token_hash: "abc123", type });
    expect(next).toBe(destination);
  });

  it.each([
    ["missing token", "type=email"],
    ["missing type", "token_hash=abc"],
    ["unknown type", "token_hash=abc&type=magiclink"],
    ["sms type", "token_hash=abc&type=sms"],
  ])("rejects a link with %s without calling Supabase", async (_case, query) => {
    const auth = fakeAuth();

    const next = await confirmEmailLink(auth, params(query));

    expect(auth.verifyOtp).not.toHaveBeenCalled();
    expect(next).toBe("/login?error=link");
  });

  it("sends an expired or reused link to login with an explanation", async () => {
    const auth = fakeAuth({ verifyOtp: vi.fn().mockResolvedValue(fail("otp_expired")) });

    const next = await confirmEmailLink(auth, params("token_hash=abc&type=email"));

    expect(next).toBe("/login?error=link");
  });

  it("ignores any redirect target in the link (no open redirect)", async () => {
    const next = await confirmEmailLink(
      fakeAuth(),
      params("token_hash=abc&type=email&next=https://evil.test&redirect_to=//evil.test"),
    );

    expect(next).toBe("/folders");
  });
});
