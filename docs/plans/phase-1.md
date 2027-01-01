# Phase 1 plan: login and folders

Written 2027-01-01 with the `planner` skill. Source: [PLAN.md Phase 1](../PLAN.md#phase-1-login-and-folders), ADRs [0003](../adr/0003-authentication.md), [0004](../adr/0004-items-in-many-folders.md), [0005](../adr/0005-access-control-in-api-and-database.md).

## Goal

A visitor can sign up, verify their email, log in, reset a forgotten password and log out. A logged-in user can create, rename and delete folders. No user can see or change another user's folders, and this holds even if the API forgets a filter.

## Acceptance criteria (PLAN.md "Done when")

- The cross-user test suite proves user A cannot see or change anything of user B's: through the API, and directly in Postgres with row-level security.

## Open questions: answered

Built with the defaults below; on 2027-01-01 the owner kept all of them, closed Dependabot #8 (ignore rule in PR #10), approved Playwright for the e2e journeys, and kept the web app on port 3000.

| # | Question | Default used | Easy to change later? |
|---|---|---|---|
| P1 | **Sign-in methods:** email + password only, or also Google / Apple / magic link? | Email + password only | Yes: Supabase adds providers by config |
| P2 | **Password rule** | At least 10 characters, no composition rules (NIST 800-63B style) | Yes: one config value |
| P3 | **Must email be verified before first login?** | Yes | Yes: one config value |
| P4 | **Folder name rules** | 1–60 characters after trimming spaces, unique per user ignoring case, no control characters | Yes, with a migration |
| P5 | **Deleting a folder** | Soft delete (hidden, recoverable by you in the database); no "trash" screen yet | Yes |
| P6 | **When a folder is deleted, what happens to items filed only there?** (matters from Phase 2) | They stay in your library as "unfiled" and can be filed again | Decide before Phase 2 |
| P7 | **Username or display name at sign-up?** | Not yet: email only. Usernames arrive with social (Phase 8) | Yes |
| P8 | **`Idempotency-Key` on create** | Deferred to Phase 2 (photo uploads, where retries really happen). A retried folder create gets a clear 409 instead | Yes |
| Q13 | **Must social features be in the first release?** | No: Phase 8, right after the MVP | Affects scope |
| Q7b | **Hours per week you can spend** | Unknown; only affects pacing | – |
| DEP | **Dependabot #8 wants Python 3.15.** PLAN.md pins 3.14 (Voyage needs < 3.15) | Close it and ignore Python minor/major image bumps, like Node | Yes |

## Design (the parts worth knowing)

**Tokens.** Supabase Auth signs access tokens with **ES256** (checked locally: `alg ES256`, issuer `http://127.0.0.1:55321/auth/v1`, audience `authenticated`). The API verifies signature, issuer, audience, expiry, `sub` and `role = authenticated` against Supabase's public keys (JWKS). No shared secret is stored anywhere.

**Sessions.** The browser never holds a token. Next.js keeps the Supabase session in **HttpOnly, SameSite=Lax (Secure in production)** cookies and calls the API server-side with `Authorization: Bearer`. `@supabase/ssr` defaults to `httpOnly: false`, but its `cookieOptions` override the default, which resolves the open check in PLAN.md §12. `proxy.ts` refreshes the session and redirects for convenience only; it is **not** the access check.

**Database.** App tables live in a private `app` schema that Supabase's auto-generated REST API does not expose. Each request runs in one transaction that does `SET LOCAL ROLE prefs_app` and sets `app.user_id` from the verified token. `prefs_app` cannot bypass row-level security, does not own the tables, and cannot `DELETE` (folders are soft-deleted). Migrations are Alembic.

**Errors.** Another user's folder is a **404**, never 403. Duplicate name is 409. Lists use cursor pagination (`limit` ≤ 100).

## Test list (written before the code)

### API unit
- Token: missing → 401 + `WWW-Authenticate: Bearer`; malformed, expired, wrong issuer, wrong audience, unknown key, attacker key reusing the real `kid`, `alg: none`, HS256 confusion, anonymous role, non-UUID `sub` → 401; valid → user; JWKS unreachable → 503
- `GET /v1/me` returns the token's user
- Folder name validation (trim, NFC, length, control characters); cursor round-trip and rejection of tampered cursors

### API integration (real Postgres)
- Create, list (paged), get, rename, delete; 409 on duplicate name ignoring case; a deleted folder's name can be reused
- **Cross-user:** B gets 404 for A's folder on get, rename and delete; A's folders never appear in B's list; both can use the same name
- **RLS backstop:** as `prefs_app` with B's id, raw SQL sees none of A's rows, cannot insert a row owned by A, cannot move a row to A; with no user set, sees nothing; `DELETE` is denied; the request session really runs as `prefs_app`

### Web unit
- Form validation (email, password ≥ 10, folder name)
- Sign-up never reveals whether an email exists; login errors are generic
- Folder actions map API 409 / 404 to friendly messages

### End to end (Playwright, local Supabase + Mailpit)
- Sign up → confirm via the email link → log in → create, rename, delete a folder → log out
- Second user cannot open the first user's folder URL
- Forgot password → email link → new password → log in

## Steps

1. Token verification + `/v1/me` (tests first)
2. Alembic, `app` schema, `prefs_app` role, folders table + RLS (integration tests first)
3. Folders service, repository, router + cross-user tests
4. Supabase auth config (confirmations, password length, email templates for server-side confirm)
5. Web: Supabase server client with HttpOnly cookies, `proxy.ts`, auth pages and actions (tests first)
6. Web: folders page (tests first)
7. Playwright journey; CI jobs for migrations and e2e
8. Verify (`verifier` skill), PR

## Risks and checks

- Local email confirmation links must point at the web app (`/auth/confirm?token_hash=...`) for a server-side flow: needs custom email templates. Done in step 4 (`supabase/templates/`).
- Port 3000 is shared with another local project. E2E tests rewrite email links onto `E2E_WEB_PORT`, so `make e2e` works either way.
- Supabase's `postgres` role is not a superuser. `GRANT prefs_app TO CURRENT_USER` must work there and in plain Postgres (tests). Checked in step 2.
- E2E in CI needs the Supabase stack (several images); if too slow, run it on `main` only.
