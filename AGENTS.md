# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor and others) and for humans working in this repo.

## What this is

**prefs** is a learning-first, production-style app. You photograph things (a candy, a restaurant dish), file them into folders, rank them Beli-style with pairwise comparisons, see S/A/B/C/D tiers, and ask an AI assistant questions that it answers from your own rankings.

- Full plan: [docs/PLAN.md](docs/PLAN.md)
- Decisions already made: [docs/adr/](docs/adr/README.md). Do not re-argue a decided ADR in code. If you think one is wrong, say so and propose a new record.
- Open design choices (D3–D13) belong to the human. **Ask before deciding one**, with options, trade-offs and a recommended default.

## Repo map

```
apps/api/            Python 3.14 · FastAPI · uv        (modular monolith)
  src/prefs/core/    config, errors, middleware, health checks
  tests/unit/        fast, no network, no Docker
  tests/integration/ real Postgres/Redis via testcontainers (needs Docker)
apps/web/            Next.js 16 · React 19 · TypeScript 6.0 · Tailwind 4
packages/api-client/ TypeScript client GENERATED from the API's OpenAPI file
supabase/            local Supabase config (Postgres, Auth, Storage)
evals/               AI eval datasets and results (from Phase 4)
labs/                throwaway learning exercises, never imported by apps
docs/                plan and decision records
.agents/skills/      agent skills (see below); .claude/skills links here
```

Module rule (from the plan): each API module owns its tables and exposes a service interface. Layers go `router → service → repository`. Routers do HTTP only. Pure logic (ranking) imports nothing from the web or the database.

## Commands

| Command | What it does |
|---|---|
| `make setup` | Install all dependencies, create `.env` from `.env.example` |
| `make dev` | Start Redis, Phoenix and Supabase, then the API (:8000) and web (:3000) |
| `make test` | Unit tests for API and web |
| `make test-integration` | API tests against real Postgres and Redis (needs Docker) |
| `make migrate` | Apply database migrations (Alembic); `make dev` runs it |
| `make e2e` | Playwright browser journeys against the running local stack (`E2E_WEB_PORT` if 3000 is busy) |
| `make lint` | Ruff, mypy, ESLint, TypeScript |
| `make gen` | Regenerate `openapi.json` and the TypeScript client |
| `make check` | Everything CI runs, locally: lint, tests, contract check |
| `make down` | Stop local services |

## Golden rules

1. **Tests first, always.** Write the failing test, run it and see it fail for the right reason, then write the code that makes it pass. No implementation without a test that demanded it. See the `test-first` skill. A bug fix starts with a test that reproduces the bug.
2. **Verify before you say "done".** Run the commands and show their output. "Should work" is not evidence. See the `verifier` skill.
3. **Never commit secrets.** `.env` is git-ignored. Only `.env.example`, with placeholder or well-known local-only values, is committed. The repo is public.
4. **Every query is scoped to its owner.** Repository functions take the owner's `user_id` from the verified token, never from the request body. Cross-user tests are required for every endpoint that touches user data.
5. **Do not hand-edit generated code.** Change the API, then run `make gen`. CI fails if `packages/api-client` is out of date.
6. **Pin what you depend on.** GitHub Actions by full commit SHA, Docker base images by digest, TypeScript to 6.0.x (see PLAN.md "version traps").
7. **AI calls are bounded from day one.** Every model call goes through the gateway with a spend cap, step limit and output limit, and is logged to `ai_runs` (Phase 4 on).
8. **Small, reviewable changes.** One concern per pull request. Conventional commit messages (`feat:`, `fix:`, `test:`, `chore:`, `docs:`, `ci:`, `refactor:`).

## API conventions

- Versioned paths: `/v1/...`. Health checks (`/health`, `/health/ready`) are unversioned.
- Errors are RFC 9457 problem details (`application/problem+json`) everywhere, including 404 and validation errors.
- Every response carries `X-Request-ID`. A valid incoming one is reused; otherwise one is generated.
- Create endpoints accept `Idempotency-Key`. Lists use cursor pagination.

## Skills

Reusable workflows live in [`.agents/skills/`](.agents/skills/). Each is a folder with a `SKILL.md`. Codex reads `.agents/skills` directly; Claude Code reads them through the `.claude/skills` symlink.

| Skill | Use it when |
|---|---|
| `planner` | Starting a feature or phase: turn it into a test list and ordered steps |
| `researcher` | You need a fact you are not sure of: a version, an API, a price |
| `test-first` | Writing any code: red, green, refactor |
| `debugger` | Something is broken: reproduce with a failing test, then fix |
| `verifier` | Before claiming anything works or opening a PR |
| `reviewer` | Reviewing a diff or PR, your own included |
| `decision-record` | A significant choice was made: write the ADR |

## Definition of done

- [ ] Tests were written first and are in the diff
- [ ] `make check` passes locally, output shown
- [ ] New behavior is visible through the running app or an HTTP call, shown
- [ ] Generated client is current (`make gen` leaves no diff)
- [ ] No secrets, no `print` debugging, no commented-out code
- [ ] ADR written if a design choice was made
- [ ] PR description says what changed, why, and how it was verified
