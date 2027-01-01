/**
 * What each auth form does, independent of Next.js and of the real Supabase
 * client (both are injected), so every rule here is unit-tested.
 *
 * Two privacy rules run through this file:
 * - Nothing tells a visitor whether an email has an account (sign-up and
 *   password reset answer the same either way; login errors are generic).
 * - Raw Supabase error text never reaches the page.
 */

type AuthError = { code?: string; message: string } | null;
type Result = Promise<{ error: AuthError }>;

const LINK_TYPES = ["email", "recovery", "email_change"] as const;
type LinkType = (typeof LINK_TYPES)[number];

/** The slice of `supabase.auth` these flows use. The real client fits it. */
export interface AuthClient {
  signUp(credentials: { email: string; password: string }): Result;
  signInWithPassword(credentials: { email: string; password: string }): Result;
  resetPasswordForEmail(email: string): Result;
  updateUser(attributes: { password: string }): Result;
  verifyOtp(params: { token_hash: string; type: LinkType }): Result;
}

export type FieldErrors = Partial<Record<"email" | "password" | "confirm", string>>;

export type FormState =
  | { status: "idle" }
  | { status: "ok" }
  | { status: "success"; message: string }
  | { status: "error"; message?: string; fieldErrors?: FieldErrors; values?: { email: string } };

const MESSAGES = {
  email: "Enter a valid email address.",
  passwordShort: "Use at least 10 characters.",
  passwordLong: "Use at most 72 characters.",
  passwordMissing: "Enter your password.",
  passwordWeak: "Choose a stronger password.",
  passwordSame: "Choose a different password from your current one.",
  mismatch: "The passwords don't match.",
  rateLimited: "Too many attempts. Wait a minute and try again.",
  generic: "Something went wrong. Try again.",
  badLogin: "Email or password is incorrect.",
  unconfirmed: "Confirm your email first: use the link we sent you.",
  checkEmail: "Check your email for a link to finish signing up.",
  resetSent: "If an account exists for that email, we sent a link to reset the password.",
  resetExpired: "Your reset link has expired. Ask for a new one.",
} as const;

const RATE_LIMIT_CODES = new Set(["over_email_send_rate_limit", "over_request_rate_limit"]);
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD = 10; // Phase 1 default P2
const MAX_PASSWORD_BYTES = 72; // bcrypt's limit, which Supabase Auth enforces

function field(form: FormData, name: string): string {
  const value = form.get(name);
  return typeof value === "string" ? value : "";
}

function readEmail(form: FormData): string | null {
  const email = field(form, "email").trim().toLowerCase();
  return email.length <= 254 && EMAIL_PATTERN.test(email) ? email : null;
}

function newPasswordError(password: string): string | undefined {
  if (password.length < MIN_PASSWORD) return MESSAGES.passwordShort;
  if (new TextEncoder().encode(password).length > MAX_PASSWORD_BYTES) return MESSAGES.passwordLong;
  return undefined;
}

function invalid(fieldErrors: FieldErrors): FormState | null {
  return Object.values(fieldErrors).some(Boolean) ? { status: "error", fieldErrors } : null;
}

/** Call Supabase; a thrown error (network down) becomes an ordinary error. */
async function attempt(call: () => Result): Promise<AuthError> {
  try {
    return (await call()).error;
  } catch {
    return { code: "network_error", message: "request failed" };
  }
}

/**
 * React resets a form after its action runs. Hand back the typed email (never
 * the password) so the page can refill it.
 */
function keepEmail(form: FormData, state: FormState): FormState {
  return state.status === "error" ? { ...state, values: { email: field(form, "email").trim() } } : state;
}

function failure(error: NonNullable<AuthError>): FormState {
  if (error.code && RATE_LIMIT_CODES.has(error.code)) {
    return { status: "error", message: MESSAGES.rateLimited };
  }
  return { status: "error", message: MESSAGES.generic };
}

export async function signUp(auth: AuthClient, form: FormData): Promise<FormState> {
  return keepEmail(form, await signUpState(auth, form));
}

export async function logIn(auth: AuthClient, form: FormData): Promise<FormState> {
  return keepEmail(form, await logInState(auth, form));
}

export async function requestPasswordReset(auth: AuthClient, form: FormData): Promise<FormState> {
  return keepEmail(form, await passwordResetState(auth, form));
}

async function signUpState(auth: AuthClient, form: FormData): Promise<FormState> {
  const email = readEmail(form);
  const password = field(form, "password");
  const problems = invalid({
    email: email ? undefined : MESSAGES.email,
    password: newPasswordError(password),
  });
  if (problems || !email) return problems ?? { status: "error" };

  const error = await attempt(() => auth.signUp({ email, password }));
  if (error && error.code !== "user_already_exists") {
    if (error.code === "weak_password") {
      return { status: "error", fieldErrors: { password: MESSAGES.passwordWeak } };
    }
    return failure(error);
  }
  // Same answer for a new and an existing account.
  return { status: "success", message: MESSAGES.checkEmail };
}

async function logInState(auth: AuthClient, form: FormData): Promise<FormState> {
  const email = readEmail(form);
  const password = field(form, "password");
  const problems = invalid({
    email: email ? undefined : MESSAGES.email,
    password: password ? undefined : MESSAGES.passwordMissing,
  });
  if (problems || !email) return problems ?? { status: "error" };

  const error = await attempt(() => auth.signInWithPassword({ email, password }));
  if (!error) return { status: "ok" };
  if (error.code === "invalid_credentials") return { status: "error", message: MESSAGES.badLogin };
  // Supabase only says this after the password checked out, so it reveals nothing new.
  if (error.code === "email_not_confirmed") {
    return { status: "error", message: MESSAGES.unconfirmed };
  }
  return failure(error);
}

async function passwordResetState(auth: AuthClient, form: FormData): Promise<FormState> {
  const email = readEmail(form);
  if (!email) return { status: "error", fieldErrors: { email: MESSAGES.email } };

  const error = await attempt(() => auth.resetPasswordForEmail(email));
  if (error?.code && RATE_LIMIT_CODES.has(error.code)) return failure(error);
  // Same answer whether or not the account exists.
  return { status: "success", message: MESSAGES.resetSent };
}

export async function updatePassword(auth: AuthClient, form: FormData): Promise<FormState> {
  const password = field(form, "password");
  const confirm = field(form, "confirm");
  const passwordError = newPasswordError(password);
  const problems = invalid({
    password: passwordError,
    confirm: !passwordError && confirm !== password ? MESSAGES.mismatch : undefined,
  });
  if (problems) return problems;

  const error = await attempt(() => auth.updateUser({ password }));
  if (!error) return { status: "ok" };
  switch (error.code) {
    case "same_password":
      return { status: "error", fieldErrors: { password: MESSAGES.passwordSame } };
    case "weak_password":
      return { status: "error", fieldErrors: { password: MESSAGES.passwordWeak } };
    case "session_not_found":
    case "session_expired":
      return { status: "error", message: MESSAGES.resetExpired };
    default:
      return failure(error);
  }
}

function isLinkType(value: string | null): value is LinkType {
  return (LINK_TYPES as readonly (string | null)[]).includes(value);
}

/**
 * Handle a link from a Supabase email; returns where to send the browser.
 * Destinations are fixed per link type: nothing in the URL can redirect
 * elsewhere.
 */
export async function confirmEmailLink(auth: AuthClient, params: URLSearchParams): Promise<string> {
  const failed = "/login?error=link";
  const tokenHash = params.get("token_hash");
  const type = params.get("type");
  if (!tokenHash || !isLinkType(type)) return failed;

  const error = await attempt(() => auth.verifyOtp({ token_hash: tokenHash, type }));
  if (error) return failed;
  return type === "recovery" ? "/reset-password" : "/folders";
}
