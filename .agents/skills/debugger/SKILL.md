---
name: debugger
description: Systematically find and fix a bug or failing check — reproduce it with a failing test, find the root cause from evidence, fix it, and keep the test as a regression guard. Use when tests, CI, the build or the running app misbehave.
---

# Debugger

Guessing and changing things until the error goes away hides bugs. Work from evidence.

## Steps

1. **Read the actual error.** The full message and stack trace, the failing command, the CI log for the failing step (`gh run view <id> --log-failed`). Note exact versions and environment (local vs CI).
2. **Reproduce it locally**, with the smallest command that shows it. If you cannot reproduce it, that difference (OS, env var, versions, service not running) is the first lead.
3. **Write a failing test that captures the bug** (see `test-first`). For CI-only failures, reproduce the CI step's command exactly.
4. **Form one hypothesis at a time** and test it with a measurement: a log line, a debugger breakpoint, a smaller input, `git bisect`. Write down what you ruled out.
5. **Fix the root cause**, not the symptom. A `try/except: pass`, a longer timeout or a skipped test is not a fix unless you can explain why it is correct.
6. **Confirm**: the new test passes, the full suite passes, and the original command or user flow now works (`verifier`).
7. **Explain** in the commit or PR: cause, fix, and how the test guards it.

## Common causes in this stack

| Symptom | Usual cause |
|---|---|
| Integration tests skip or hang | Docker Desktop not running; testcontainers cannot reach the socket |
| `ModuleNotFoundError: prefs` | Not running through `uv run`, or the venv is stale (`uv sync`) |
| Web can't reach API | `API_URL` not set, API not on :8000, or CORS origin mismatch |
| Contract check fails in CI | `make gen` not run after changing the API |
| Type errors after install | TypeScript drifted past 6.0.x; check `pnpm why typescript` |
| SSL errors from Python | Using a system Python without certificates; use uv's Python |
