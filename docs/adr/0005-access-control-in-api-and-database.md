# 0005. Enforce access rules in both the API and the database

- **Status:** accepted
- **Date:** 2026-12-24
- **Deciders:** seenmanatee
- **Plan choice:** D7

## Context

The app will be public and social (Q1), so strangers will hold accounts and some data will be shared on purpose. A single missed `WHERE owner_id = ...` would leak someone's private folders. Supabase exposes Postgres through its own API unless we prevent it.

## Decision

Two independent layers:

1. **API (primary).** Every repository function takes the acting user's ID from the verified token and filters on it. Visibility rules (private, shared) live in the service layer, written once and unit-tested.
2. **Database (backstop).** App tables live in a private schema that Supabase's auto-generated API does not expose. Row-level security is enabled on every table, with policies that mirror the API rules, and the API connects as a role that is subject to them, with the user ID set per transaction.

Another user's resource returns **404, not 403**, so existence is never confirmed.

## Options considered

| Option | Gain | Give up |
|---|---|---|
| API code only | Easy to read, test and debug | One forgotten filter leaks data |
| Database only (RLS) | Can't be skipped by a careless query | Rules hidden in SQL, harder to test and debug |
| **Both** | Defence in depth: either layer alone still protects data | Rules in two places that must agree |

## Consequences

- Every endpoint touching user data gets cross-user tests, and separate integration tests prove RLS blocks direct SQL even when the API filter is removed.
- Sharing (Q1) must be expressed in both layers; a shared-folder rule that exists only in Python is a bug.
- Migrations must add RLS policies in the same change as the table.

## Revisit when

RLS policies become the main source of bugs or slow queries measurably. Then consider keeping RLS only on the tables that hold private content.
