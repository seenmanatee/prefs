/**
 * Redirect rules and session-cookie settings.
 *
 * These redirects are convenience only. Access control is the API's job:
 * it verifies the token on every request (ADR 0005).
 */

const SIGNED_IN_ONLY = ["/folders", "/reset-password"];
const SIGNED_OUT_ONLY = ["/login", "/signup", "/forgot-password"];
const HOME = "/folders";

function within(pathname: string, prefix: string): boolean {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

/** Where to redirect this request, or null to let it through. */
export function routeFor(pathname: string, session: { signedIn: boolean }): string | null {
  if (!session.signedIn && SIGNED_IN_ONLY.some((p) => within(pathname, p))) {
    return `/login?next=${encodeURIComponent(pathname)}`;
  }
  if (session.signedIn && SIGNED_OUT_ONLY.some((p) => within(pathname, p))) {
    return HOME;
  }
  return null;
}

/** A `?next=` value, if it is a path inside this app; otherwise the home page. */
export function safeNextPath(value: string | null): string {
  if (!value?.startsWith("/")) return HOME;
  // Reject "//host" and "/\host" (browsers treat both as another site), and
  // encoded variants of them.
  let decoded: string;
  try {
    decoded = decodeURIComponent(value);
  } catch {
    return HOME;
  }
  if (/^\/[/\\]/.test(value) || /^\/[/\\]/.test(decoded)) return HOME;
  return value;
}

/** The browser stores the session, but page scripts can never read it. */
export function sessionCookieOptions(nodeEnv: string | undefined) {
  return {
    httpOnly: true,
    sameSite: "lax" as const,
    secure: nodeEnv === "production",
    path: "/",
  };
}
