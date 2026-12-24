---
name: test-first
description: Test-driven development for this repo. Use before writing ANY implementation code — new feature, endpoint, bug fix or refactor. Write failing tests first, watch them fail, then write the minimum code to pass, then refactor.
---

# Test first (red → green → refactor)

This repo's non-negotiable rule: **tests are written before the code they test.** The tests are the specification. Code exists only to make a failing test pass.

## The loop

1. **List the behaviors.** Before touching code, write a short list of the behaviors the change needs, in plain words ("returns 404 problem details for an unknown folder", "user A cannot read user B's item"). Include edge cases and failure paths, not just the happy path.
2. **Red.** Write the tests for those behaviors. Run them. **They must fail, and fail for the right reason** — an assertion about behavior, not an `ImportError` or a typo. If a test passes before the code exists, it tests nothing: fix the test.
   - It is fine to create empty stubs (a function that raises `NotImplementedError`, a route that is not registered) so the failure is an assertion failure.
3. **Green.** Write the *simplest* code that makes the tests pass. No extra features "while you are there". Run the tests again; show them passing.
4. **Refactor.** Clean up names, duplication and structure with the tests green. Run them after every change.
5. **Commit in that order** when practical: a `test:` commit with the failing tests, then a `feat:`/`fix:` commit with the implementation. This makes the test-first history reviewable.

When reporting progress, show the red run and the green run (the relevant lines of output), not just the final state.

## Which test, where

| What you are building | Test level | Location | Tool |
|---|---|---|---|
| Pure logic (ranking, tiers, prompt building) | Unit, plus property-based for invariants | `apps/api/tests/unit/` | pytest, Hypothesis |
| HTTP behavior (status, body, headers, errors) | Unit with dependency overrides / fakes | `apps/api/tests/unit/` | pytest + FastAPI `TestClient` |
| SQL, migrations, row-level security, Redis | Integration against real services | `apps/api/tests/integration/` | pytest + testcontainers, marker `integration` |
| React components and client helpers | Unit | `apps/web/src/**/*.test.ts(x)` | Vitest + Testing Library |
| Whole user journeys | End to end (from Phase 1) | `apps/web/e2e/` | Playwright |
| AI behavior | Evals (from Phase 4) | `evals/` | Pydantic Evals |

Rules of thumb:
- **Fake at the boundary, not in the middle.** Replace the database, Redis or the model provider through FastAPI dependency overrides or a protocol/interface. Do not mock your own service functions.
- **One behavior per test**, named for the behavior: `test_ready_returns_503_when_redis_is_down`, not `test_ready_2`.
- **Arrange / act / assert**, visibly separated.
- **Security behaviors are tests too:** every endpoint touching user data gets a cross-user test (user A's token cannot read, change or even confirm the existence of user B's data — expect 404, not 403).
- **Every bug gets a regression test** that fails before the fix.
- AI tests in CI use a fake model; real-model evals run on demand, under a spend cap.

## Commands

```bash
make test                       # all unit tests (api + web)
cd apps/api && uv run pytest tests/unit -k ready -x   # focused API run
make test-integration           # needs Docker running
pnpm --filter web test          # web unit tests
```

## Anti-patterns to refuse

- Writing implementation and tests together, then claiming TDD.
- Weakening or deleting a failing test to make the build green.
- Snapshot tests as the only check of behavior.
- Tests that depend on order, the clock, the network or real API keys.
