---
name: reviewer
description: Review a diff or pull request for this repo the way a senior engineer at a strong company would — correctness, security, test-first discipline, API conventions, data safety and AI risks. Use on every PR, including your own before asking for review.
---

# Reviewer

Find real problems, ranked by severity. A short list of true findings beats a long list of opinions.

## How to review

1. **Understand intent.** Read the PR description, the linked plan or phase, and any ADR it relies on. Review the change against what it claims to do.
2. **Read the tests first.** Do they specify the behavior? Were they written first (look for a `test:` commit before the implementation, or ask)? Would they fail if the code were wrong? Missing failure paths and cross-user tests are findings.
3. **Read the code**, then **run it** if anything is unclear (check out the branch; `make check`).
4. **Report findings** with `file:line`, what is wrong, a concrete scenario that breaks, and a suggested fix.

## Checklist

**Correctness**
- Edge cases: empty, one, many, duplicates, unicode, very large inputs, concurrency (two requests at once).
- Error paths return RFC 9457 problem details with the right status; nothing leaks a stack trace.
- Transactions: things that must happen together are in one transaction (e.g. "photo uploaded" + "job queued").

**Security** (PLAN.md §8)
- Every query is filtered by the owner from the verified token. User-controlled IDs are never trusted alone.
- Another user's resource returns 404, not 403 (do not confirm existence).
- No secrets or tokens in code, logs, URLs or error messages. Logs carry request IDs, not personal data.
- Input limits: size, type, length, pagination caps.
- Next.js middleware/proxy is never the only authorization check.

**AI** (PLAN.md §7–8, OWASP LLM Top 10)
- Model calls go through the gateway, with a spend cap, step limit and `max_tokens`.
- User notes and photo text are treated as data in prompts; tools are read-only and scoped to the user.
- Answers reference database IDs that the server hydrates; model text is rendered as plain text.

**Design and maintainability**
- Module boundaries: no module reaches into another's tables. Routers do HTTP only.
- Generated client regenerated, not hand-edited.
- Names say what things are; no dead code, no speculative abstractions.
- Migrations are reversible and safe on a populated table.

**Ops**
- Dependencies pinned; new Actions pinned by SHA; Docker images by digest.
- Config comes from environment variables with safe defaults, documented in `.env.example`.

## Severity

| Level | Meaning |
|---|---|
| **Blocker** | Bug, security hole, data loss, or missing tests for new behavior |
| **Should fix** | Likely to cause a problem soon, or breaks a repo convention |
| **Nit** | Style or taste; author's call |

End with a one-line verdict: approve, approve with nits, or request changes.
