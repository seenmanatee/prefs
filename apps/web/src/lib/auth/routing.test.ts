import { describe, expect, it } from "vitest";

import { routeFor, safeNextPath, sessionCookieOptions } from "./routing";

describe("routeFor", () => {
  it.each(["/folders", "/folders/123", "/reset-password"])(
    "sends a signed-out visitor from %s to login, remembering where they were",
    (path) => {
      expect(routeFor(path, { signedIn: false })).toBe(`/login?next=${encodeURIComponent(path)}`);
    },
  );

  it.each(["/login", "/signup", "/forgot-password"])(
    "sends a signed-in user from %s to their folders",
    (path) => {
      expect(routeFor(path, { signedIn: true })).toBe("/folders");
    },
  );

  it.each([
    ["/", false],
    ["/", true],
    ["/login", false],
    ["/folders", true],
    ["/auth/confirm", false],
    ["/auth/confirm", true],
    ["/foldersX", false], // a prefix of a protected path is not protected
  ])("lets %s through (signed in: %s)", (path, signedIn) => {
    expect(routeFor(path, { signedIn })).toBeNull();
  });
});

describe("safeNextPath", () => {
  it.each(["/folders", "/folders/abc?x=1", "/"])("keeps the in-app path %s", (path) => {
    expect(safeNextPath(path)).toBe(path);
  });

  it.each([
    null,
    "",
    "https://evil.test",
    "//evil.test",
    "/\\evil.test",
    "javascript:alert(1)",
    "folders",
    "/%2F%2Fevil.test",
  ])("replaces %s with /folders", (value) => {
    expect(safeNextPath(value)).toBe("/folders");
  });
});

describe("sessionCookieOptions", () => {
  it("keeps the session out of reach of page scripts", () => {
    expect(sessionCookieOptions("development")).toEqual({
      httpOnly: true,
      sameSite: "lax",
      secure: false,
      path: "/",
    });
  });

  it("is Secure in production", () => {
    expect(sessionCookieOptions("production").secure).toBe(true);
  });
});
