# 3. Supabase Auth for login

- **Status:** accepted, 2026-12-19
- **Plan reference:** D6

## Context

The app needs secure sign-up, email verification, login and password reset. It must run on a laptop, support a separate Python API, and later work from a mobile app. We will not write our own password hashing or token signing.

## Decision

Supabase Auth manages accounts and issues tokens signed with an asymmetric key. The API verifies each token itself, using Supabase's published public keys, and checks signature, issuer, audience and expiry. On the web, the session is handled on the server and kept in HttpOnly cookies.

## Options considered

- **Better Auth.** Full control, with sessions in our own tables. It is a TypeScript library, so it fits poorly with a Python API.
- **Clerk.** The fastest route to polished screens, but users live on its servers and it teaches the least.

## Consequences

- Users live in the same Postgres as the app's data.
- The API can check tokens without calling Supabase on every request.
- A signed token stays valid until it expires, even after logout. Token lifetimes should therefore be short.
- If a signing key is revoked in an emergency, the API keeps trusting it until its cached copy refreshes. The cache needs a short lifetime.
- Supabase also offers an automatic public API over the database. App tables go in a private schema so that it cannot reach them.
- Knowing *who* someone is does not decide *what* they may do. Access rules are a separate choice (D7).

## To confirm in Phase 1

The server-only HttpOnly cookie flow works with Supabase's Next.js library, which is still pre-1.0.

## Revisit when

We need a login feature Supabase lacks, or pricing becomes a problem.
