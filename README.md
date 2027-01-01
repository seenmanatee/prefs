# prefs

Photograph anything, file it into folders, rank it Beli-style, and ask an AI assistant that answers from **your** rankings.

> "Recommend me a candy, could go for some chocolate."
> → "Your top candies: 1. Nerds 2. Hershey's 3. Airheads. Since you want chocolate: Hershey's."

A learning project built like production software: a typed API contract, test-first development, CI on every pull request, containers, and an AI layer with evals and spend limits.

## Stack

| Layer | Choice |
|---|---|
| Web | Next.js 16, React 19, TypeScript 6.0, Tailwind 4 |
| API | Python 3.14, FastAPI, modular monolith (`apps/api`) |
| Contract | OpenAPI → generated TypeScript client (`packages/api-client`) |
| Data | Supabase (Postgres, Auth, Storage), Redis |
| AI | Claude behind a model gateway, evals, OpenTelemetry → Phoenix |
| Ops | Docker, GitHub Actions, uv, pnpm |

Why each was chosen: [docs/PLAN.md](docs/PLAN.md) and the [decision records](docs/adr/README.md).

## Quick start

Needs Docker Desktop (running), [uv](https://docs.astral.sh/uv/), [pnpm](https://pnpm.io/) and Node 24.

```bash
make setup   # install dependencies, create .env
make dev     # local services + API on :8000 + web on :3000
make check   # what CI runs: lint, types, tests, contract
make e2e     # browser journeys against the running stack (after `make dev`)
```

| Local URL | What |
|---|---|
| http://127.0.0.1:3000 | Web app (use this host: email links point here, and cookies don't carry over from `localhost`) |
| http://127.0.0.1:55324 | Mailpit: sign-up and password-reset emails sent locally land here |
| http://localhost:8000/docs | API docs (OpenAPI) |
| http://localhost:55323 | Supabase Studio (prefs uses ports 553xx, not the CLI's 543xx) |
| http://localhost:6006 | Phoenix, AI traces |

## Working in this repo

Read [AGENTS.md](AGENTS.md) first. The short version: **tests first**, verify before claiming done, never commit secrets, regenerate the client instead of editing it.

## Status

Phase 0 (foundations). See the [build phases](docs/PLAN.md#10-build-phases).

## License

[MIT](LICENSE)
