---
name: verifier
description: Prove a change works before saying it does — run linters, type checks, tests and the contract check, exercise the running app, and check the acceptance criteria. Use before reporting a task done, before committing, and before opening a pull request.
---

# Verifier

"It compiles" and "the tests I wrote pass" are not the same as "it works." Verification produces **evidence** a reviewer can trust.

## Checklist

Run these and keep the output:

1. **Static checks** — `make lint` (Ruff, mypy, ESLint, `tsc --noEmit`).
2. **Unit tests** — `make test`. Note the counts. Confirm the new tests are among them (a test that never ran proves nothing).
3. **Integration tests** — `make test-integration` when the change touches SQL, migrations, Redis, auth or anything behind a network call. Needs Docker.
4. **Contract** — `make gen` then `git diff --exit-code packages/api-client`. A diff means the client is stale; commit the regenerated files.
5. **Run it for real.** Start what changed (`make dev`, or just the API) and exercise the behavior from outside:
   - API: `curl -i localhost:8000/...` — check status, headers (`X-Request-ID`, `Content-Type`) and body.
   - Web: open the page (browser tool or Playwright) and confirm what a user sees, including the error state.
6. **Acceptance criteria** — go through the phase's "Done when" (docs/PLAN.md) or the plan's criteria one by one, and mark each as shown, not shown, or not applicable.
7. **Failure paths** — stop a dependency (e.g. `docker compose stop redis`) and confirm the app degrades the way the tests claim.
8. **Cleanliness** — `git status` shows only intended files; no `.env`, no debug prints, no large binaries.

`make check` runs steps 1, 2 and 4 together, the same as CI.

## Reporting

- Lead with the result: what passed, what failed, what you could not check and why.
- Quote the decisive lines of output (test summary, curl status line), not whole logs.
- **Never report success for a step you skipped.** Say "not run: Docker was down" instead.
- If something failed, say so plainly, then switch to the `debugger` skill.
