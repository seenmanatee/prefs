# Prefs: MVP plan

Draft 4, 2026-12-24. "Prefs" is a working name taken from the folder. **Phase 0 is built** ([PR #1](https://github.com/seenmanatee/prefs/pull/1)).

**Decided so far:** D1 service boundaries, D2 backend language, D5 items in many folders, D6 login and D7 access rules. Answered: Q1 (public, social), Q4 (comparisons), Q7, Q10, Q12. See the [decision records](adr/README.md).

**Still yours to do:** answer the [clarification questions](#13-clarification-questions) and make the remaining [design choices](#14-design-choices-for-you-to-make). Everything before those sections describes the design you would get by accepting every default.

**Contents:** [1 Summary](#1-summary) · [2 Scope](#2-mvp-scope) · [3 Stack](#3-stack-decisions) · [4 Architecture](#4-architecture) · [5 Data model](#5-data-model) · [6 Ranking](#6-ranking-and-tiers) · [7 AI system](#7-ai-system) · [8 Security](#8-security) · [9 Engineering practices](#9-engineering-practices) · [10 Phases](#10-build-phases) · [11 Setup](#11-local-setup) · [12 Risks](#12-risks-and-open-checks) · [13 Clarification questions](#13-clarification-questions) · [14 Design choices](#14-design-choices-for-you-to-make) · [15 Sources](#15-sources)

---

## 1. Summary

You photograph something, label it, file it in a folder and rank it against the other things in that folder. An assistant then answers questions such as "recommend me a candy, I could go for chocolate" using your own rankings.

| Area | Recommendation | Main reason |
|---|---|---|
| Web app | Next.js 16.5 + React 19 + TypeScript 6.0 | What you suggested, and it deploys cleanly to Vercel |
| Backend | **Python + FastAPI**, as a separate service | AI is your main learning goal, and Python has the deepest AI tooling. A separate API is also what a mobile app needs |
| Data | Postgres through Supabase, with pgvector | One database for relational data, search, vectors and the job queue |
| Login | Supabase Auth, with tokens verified by the API | Works the same for web and mobile, and runs locally |
| AI | Claude behind a swappable interface. Hand-written agent loop first, then Pydantic AI | You learn what a framework does before you rely on one |
| AI quality | A test set ("evals") written before any tuning | This is what separates production AI work from demos |
| Structure | One repo, one API codebase, one background worker | Clear boundaries without running microservices for one user |

**The most important design choice:** the model never decides the facts. Postgres decides what ranks first. The model works out what you are asking for, calls tools to fetch the matching items, and explains the result. It returns item IDs, and the server fills in names, photos and ranks. It therefore cannot invent a candy or misreport a ranking.

---

## 2. MVP scope

**In**

1. Sign up, verify email, log in, log out, reset password
2. Create, rename and delete folders
3. Take or upload a photo, add a label and notes, choose a folder
4. AI suggests the label and attributes from the photo, and you confirm or edit
5. Rank items with "which do you prefer?" comparisons, giving a 0–10 score and an S/A/B/C/D tier
6. Ask the assistant for recommendations drawn from your own items

**Out for now:** native mobile app, recommending things you have never logged, payments, notifications.

**Social comes right after the MVP (Q1).** The app will be public, with sharing, but social features are built as Phase 8 so the MVP stays reachable. Phase 1 still prepares for it: public sign-up hardening, a `visibility` column on folders (default `private`), and access rules written so "shared with me" is a new rule, not a rewrite. See Q13 for the open scope question.

**The MVP is done when** a new user can sign up, add ten candies with photos, rank them, ask "what should I have today, maybe chocolate?" and get a correct answer that matches their rankings. This must run on your laptop from a clean clone, with all tests passing.

---

## 3. Stack decisions

Versions were checked against the package registries on 2026-12-18.

### Backend language: the biggest choice

| | Python + FastAPI (recommended) | TypeScript only (Next.js, or NestJS 12) | Java + Spring Boot 4.2 |
|---|---|---|---|
| AI ecosystem | Deepest: agents, evals, embeddings, data tools | Good for chat and streaming, thinner for evals and data work | Spring AI 2.x is now stable and credible, but has fewer examples |
| What you learn | AI engineering, API design, async, a second language | One language end to end | Enterprise patterns: dependency injection, JPA, the JVM |
| Cost to you | Two languages in one repo | Least setup | Most setup. Java is not installed on this Mac |
| Best if | AI is the main goal | Shipping fastest is the main goal | You are aiming for Java-heavy backend teams |

The architecture below stays the same whichever you choose, so you could rebuild one service in Spring Boot later as an exercise.

### Everything else

| Area | Choice | Considered and not chosen |
|---|---|---|
| UI | Tailwind 4, shadcn/ui, TanStack Query 5 | – |
| API contract | FastAPI generates an OpenAPI file, and a typed TypeScript client is generated from it | Hand-written types drift. tRPC only works with a TypeScript backend |
| Database access | SQLAlchemy 2.1, Alembic migrations, psycopg 3 | – |
| Auth | Supabase Auth | **Better Auth** is strong (Vercel acquired it in July 2026) but is a TypeScript library that lives inside the web app, which fits a Python API less well. **Clerk** is polished but holds your users on its servers and teaches you less |
| Vector search | pgvector in the same Postgres | A separate vector database is unnecessary at this size |
| Background jobs | Procrastinate (queue stored in Postgres) | **arq** is in maintenance-only mode. **Celery** needs a separate broker. **Temporal** and **DBOS** are worth learning later for long multi-step workflows |
| Redis | Rate limits, AI spend counters, short-lived caches | Not used as the job queue or as a source of truth |
| Agent framework | Pydantic AI 2.x | **LangGraph** suits branching, long-running workflows, which this is not yet. **Vercel AI SDK** is TypeScript-first |
| AI tracing | OpenTelemetry, viewed in Phoenix | **Langfuse** is excellent, but self-hosting v4 needs two app containers plus Postgres, Redis, ClickHouse and object storage. OpenTelemetry keeps the switch cheap |
| Python tooling | uv, Ruff, mypy, pytest | – |
| JS tooling | pnpm, ESLint, Vitest, Playwright | Turborepo can wait until there is more than one JS app |

### Version traps found during research

- **Pin TypeScript to 6.0.x.** A plain install gives 7.1, but `typescript-eslint` and `eslint-config-next` currently require below 6.1.
- **Use Next.js 16.5.2 or later.** A security release on 15 December fixed several high-severity issues, including two denial-of-service bugs triggered by crafted *uploaded images*. Those matter directly for a photo app.
- **Use Python 3.14, not 3.15.** Some AI packages, including Voyage's, do not support 3.15 yet.
- **Do not rely on pgvector 1.0 features.** It came out on 8 December, and I could not confirm which version Supabase ships.

---

## 4. Architecture

```
 Browser (later: Expo mobile app)
    │  HTTPS                         │ photo goes straight to storage
    ▼                                │ using a short-lived signed URL
 Next.js web app                     │
  pages + session cookies            │
    │  Bearer token                  ▼
    ▼                            Supabase Storage (private bucket)
 FastAPI  /v1 ───────────────┐       ▲
  accounts · catalog         │       │ read original, write clean copies
  ranking · media            │       │
  assistant                  ▼       │
    │        │          Postgres ◄── Worker (same codebase, separate process)
    │        │          data · vectors · job queue
    │        ▼               ▲       │
    │      Redis             │       │
    │   rate limits,         │       ▼
    │   spend counters       │    Model providers
    └────────────────────────┴──► Claude (chat, vision) · Voyage (embeddings)

 All services send OpenTelemetry traces ──► Phoenix (local)
```

**A modular monolith, not microservices.** Each module owns its tables and exposes a small service interface. Other modules call that interface and never touch its tables directly. Splitting one out later is then straightforward.

**Layers inside each module:** `router` (HTTP only) → `service` (rules and transactions) → `repository` (SQL). The ranking logic is pure Python with no database or web imports, which makes it easy to test thoroughly.

### Repository layout

```
prefs/
├── apps/
│   ├── web/                  Next.js
│   └── api/
│       ├── src/prefs/
│       │   ├── core/         config, auth, database, errors, telemetry
│       │   ├── accounts/  catalog/  media/  ranking/  assistant/
│       │   └── worker.py
│       ├── migrations/
│       └── tests/            unit/  integration/
├── packages/api-client/      generated TypeScript client
├── evals/                    datasets, graders, saved results
├── labs/                     small learning exercises, not shipped
├── supabase/                 local Supabase config
├── docs/adr/                 decision records
├── .github/workflows/
├── compose.yaml              Redis and Phoenix
└── Makefile                  make setup | dev | test | lint | eval
```

### What happens when you add a photo

1. The web app asks the API to create an item. The API returns an item ID and a signed upload URL.
2. The browser uploads directly to storage. This avoids Vercel's default 4.5 MB request limit and keeps large files off the API.
3. The browser tells the API that the upload finished. In **one database transaction** the API marks the photo uploaded and queues a job, so neither can happen without the other.
4. The worker checks that the file really is an image, strips metadata (phone photos can contain **GPS coordinates**), converts it to WebP at a few sizes and deletes the original.
5. The worker asks a vision model for a suggested label and attributes.
6. You see the suggestion and confirm or edit it. Your version always wins.

If AI is slow or down, the item still saves. Every AI step is an enhancement, never a blocker.

---

## 5. Data model

| Table | Key columns | Notes |
|---|---|---|
| `profiles` | `id` (same as the auth user), `display_name` | |
| `folders` | `id`, `owner_id`, `name`, `visibility`, `deleted_at` | Name unique per owner, ignoring case. `visibility` is `private` until Phase 8 |
| `items` | `id`, `owner_id`, `label`, `notes`, `attributes` (JSONB), `search_text` (tsvector) | Not tied to one folder ([ADR 4](adr/0004-items-in-many-folders.md)) |
| `folder_items` | `folder_id` + `item_id` (key), `added_at` | Which folders an item is filed in. Both must belong to the same owner |
| `photos` | `id`, `item_id`, `storage_key`, `status`, `sha256` | `pending → uploaded → processing → ready / failed` |
| `rankings` | `folder_id` + `item_id` (key), `sentiment`, `position` | Source of truth for order, one per item per folder |
| `comparisons` | `folder_id`, `winner_id`, `loser_id`, `created_at` | Append-only, never edited |
| `ranking_sessions` | `folder_id`, `item_id`, `low`, `high`, `folder_version` | Progress through one set of questions |
| `item_embeddings` | `item_id`, `model`, `content_hash`, `embedding` | Records the model, so you can re-embed safely |
| `conversations`, `messages` | `owner_id`, `role`, `content` | Chat history is kept on the server |
| `ai_runs` | `feature`, `model`, `prompt_version`, token counts, `cost_usd`, `latency_ms`, `trace_id` | One row per AI run |

Two choices worth understanding:

- **Scores and tiers are calculated, not stored.** They follow from `position`, so they can never disagree with it.
- **Every comparison is kept forever.** It costs almost nothing and gives you a real preference dataset for later machine-learning work.

---

## 6. Ranking and tiers

Beli has not published its exact formula. What reviews describe is "did you like it?", then head-to-head choices, then a score based on position. The numbers below are my own proposal.

1. **Pick a bucket:** liked it, it was fine, or didn't like it.
2. **Answer "which do you prefer?"** against the middle item of that bucket, then the middle of the remaining half, and so on. This is binary search, so even 100 items in a bucket need at most 7 questions.
3. **Calculate the score** by spreading items evenly across the bucket's range:

| Bucket | Score range |
|---|---|
| Liked | 6.7 – 10 |
| Fine | 3.4 – 6.6 |
| Didn't like | 0 – 3.3 |

4. **Apply thresholds:** S ≥ 9.0, A ≥ 7.5, B ≥ 5.0, C ≥ 2.5, D below 2.5.

**Consequences to know about**

- Position-based scores make tiers *relative*. I simulated these numbers: about a third of the things you liked will always be S, a liked item never falls below B, and a "fine" item never rises above B.
- With only one or two items, the top one would be an instant 10.0. Scores are therefore shown as "provisional" until a folder has five ranked items.
- "Too close to call" must be allowed. It places the new item directly below the one it was compared with.
- Two open tabs could corrupt the order. Each write locks the folder, and a session restarts if the list changed underneath it.

**Later experiment:** fit a Bradley–Terry or Elo-style model to the `comparisons` table and see whether it predicts your choices better than simple ordering.

---

## 7. AI system

This is the main learning track, so it is built in steps. Each step must beat the previous one on a measured test set.

### 7.1 Two AI features

| | Photo autofill | Assistant |
|---|---|---|
| Type | Single call with a fixed output schema | Agent: the model chooses which tools to call |
| Runs in | Background worker | Live request, streamed to the browser |
| Input | Photo plus folder name | Question plus recent conversation |
| Output | Label, brand, category, attributes such as `chocolate`, `sour`, `chewy`, and a confidence | Short text plus a list of item IDs with reasons |
| Main quality check | Are the fields correct? | Right items, right order, nothing invented |

Autofill also makes the assistant better. If the photo step records `chocolate: true` on Hershey's, a chocolate question can be answered even when you wrote no notes.

### 7.2 The assistant's tools

All tools are read-only. The signed-in user's ID is added by the server and is never visible to the model, so no prompt can make it read another person's data.

| Tool | Returns |
|---|---|
| `list_folders()` | Folder names and item counts |
| `get_top_items(folder, tier?, limit)` | Items in ranked order, straight from SQL |
| `search_items(query, folder?, limit)` | Items matching attributes or keywords, with their rank. Search by meaning is added in Phase 6 if it earns its place (D11) |
| `get_item(id)` | Full notes and attributes |

Your example then works like this:

```
"recommend me a candy today, could go for some chocolate"
  → get_top_items("candy", limit=3)            → Nerds, Hershey's, Airheads
  → search_items("chocolate", "candy")         → Hershey's
  → { sections: [ {title: "Your top candies",          items: [id1, id2, id3]},
                  {title: "Since you want chocolate",  items: [id2]} ],
      follow_up: "Is there anything else I can help with?" }
  → the server checks every ID belongs to you, then fills in names, photos and tiers
```

The response is sent as a small stream of events (`status`, `result`, `error`, `done`). Web and mobile can both read that, and it avoids depending on a vendor's chat protocol.

### 7.3 Learning path

| Step | What you build | Concept |
|---|---|---|
| 1 | Photo autofill with one structured-output call | Prompting, vision, schemas, validation |
| 2 | Agent loop by hand with the plain Anthropic SDK, in `labs/` | What an agent really is: a loop, tools and a stop condition |
| 3 | About 50 test questions with known correct answers, plus graders | Evals, the most valuable skill here |
| 4 | **Baseline:** put the whole folder in the prompt with no search at all | Long context, and knowing when retrieval is unnecessary |
| 5 | The same loop in Pydantic AI, wired into the product | What frameworks add, and what they hide |
| 6 | Keyword search, then vector search, then both merged | Embeddings, hybrid search, rank fusion, reranking |
| 7 | Compare models and effort levels on your own test set | Choosing on cost, speed and quality |
| 8 | Tracing, caching, budgets and injection tests | Running AI in production |

**Step 4 matters.** A folder of 50 candies fits easily in one prompt, so search may not help at first. Many projects add a vector database because tutorials do. You will have numbers showing when it starts to pay off.

### 7.4 Models

Everything goes through one `ModelGateway` interface, so changing models is a config change.

| Use | Start with | Compare against |
|---|---|---|
| Assistant | Claude Opus 5.5 (Anthropic's suggested starting point for agents) | Sonnet 5.5, Haiku 5.5, and any other provider you like |
| Photo autofill | Claude Haiku 5.5 (suited to high-volume work that is easy to check) | Sonnet 5.5, Opus 5.5 |
| Embeddings | `voyage-4` (Anthropic has no embedding model) | `voyage-multimodal-3.5`, which puts photos and text in the same space |

**Estimated cost.** List prices with no caching. The token counts are my assumptions: 12,000 in and 1,000 out per question, and 2,000 in and 300 out per photo.

| Model | Price per 1M tokens (in / out) | 1,000 questions | 1,000 photos | One 50-question eval run |
|---|---|---|---|---|
| Haiku 5.5 | $0.10 / $0.50 | $1.70 | $0.35 | $0.09 |
| Sonnet 5.5 | $2 / $10 | $34 | $7 | $1.70 |
| Opus 5.5 | $4 / $20 | $68 | $14 | $3.40 |

The 40x gap between Haiku and Opus is the reason step 7 exists. If Haiku scores as well on *your* questions, use it. Voyage's first 200 million tokens are free, which should cover all of development.

**Managed alternative:** Anthropic also offers Managed Agents, which hosts the agent loop for you. I left it out because writing the loop and swapping models are both goals here.

### 7.5 How evals work here

The test data is a fixed seeded user with known folders and rankings, so every question has a checkable answer.

| Check | Method | Target |
|---|---|---|
| Every returned item exists and belongs to the user | Code | 100%, blocks release |
| Order matches the database | Code | 100%, blocks release |
| The right items were found | Code (recall in the top 5) | ≥ 90% |
| Constraints respected ("no nuts", "not sour") | Code against attributes | ≥ 95% |
| Admits it when nothing fits, instead of forcing an answer | Code plus a model as judge | ≥ 90% |
| Helpful, natural tone | Model as judge, spot-checked by you | Track the trend |
| Cost and response time | Recorded per run | Budget to be set after the baseline |

Pull requests run the same code paths against a fake model, which is free and gives the same result every time. Real-model evals run when you trigger them, with a spending cap.

---

## 8. Security

| Risk | Control |
|---|---|
| One user reading another's data | Every query filters by owner in the repository layer. Postgres row-level security acts as a second, independent check. Tests try cross-user access on every endpoint |
| Supabase's automatic public API exposing tables | App tables live in a private schema that is not exposed. The FastAPI service is the only way in |
| Stolen sessions | Session handled on the server in HttpOnly, Secure, SameSite cookies. The API verifies token signature, issuer, audience and expiry using Supabase's public keys |
| Relying on Next.js middleware for access control | Not done. The Next.js team states that it is not an authorization boundary |
| Malicious uploads | Size and type limits, real content checks, re-encoding, random file names, private bucket, short-lived links |
| Location leaking from photos | Metadata is stripped before anything else uses the file |
| Account probing and brute force | Rate limits, and identical responses whether or not an email exists |
| Leaked secrets | `.env` ignored by git, secret scanning before commit and in CI |
| Compromised CI dependencies | Actions pinned to full commit hashes. In March 2026 attackers moved nearly every version tag of the popular `trivy-action` to malicious code |

**AI-specific risks, from the OWASP LLM Top 10 (2026)**

| Risk | Control |
|---|---|
| Prompt injection, including text inside a photo | Notes and photo text are treated as data. Tools are read-only and limited to your own items, so a successful injection has little to reach |
| Sensitive information disclosure | Only the fields needed are sent. Traces stay local and leave out photos by default |
| Excessive agency | No write tools in the MVP. Any future one will need a confirmation click |
| Unbounded consumption | Per-user rate limit, daily spend cap, and limits on loop steps and output length, **added with the very first model call** |
| Misinformation | Answers are tied to database IDs, as described above |
| Improper output handling | Model text is displayed as plain text, never as HTML |

---

## 9. Engineering practices

**API conventions, in the style of Stripe**

- Versioned paths (`/v1/...`) and cursor-based pagination
- `Idempotency-Key` on create requests, so a retry on bad wifi does not create two candies
- One error format everywhere (RFC 9457 problem details)
- A request ID in every response and log line

**Testing**

| Level | Tool | Focus |
|---|---|---|
| Unit | pytest, Vitest | Ranking rules, tier boundaries, prompt building |
| Property-based | Hypothesis | Any sequence of answers leaves a valid order with no gaps or duplicates |
| Integration | pytest with a real Postgres | Queries, migrations, access rules |
| Contract | CI check | The generated client matches the API |
| End to end | Playwright | Sign up → add → rank → ask |
| AI | `evals/` | See 7.5 |

**Git and GitHub:** short-lived branches, pull requests into a protected `main`, conventional commit messages, a PR template, automated dependency updates, and a short decision record in `docs/adr/` for each significant choice.

**CI on each pull request:** lint, type check, unit tests, integration tests, contract check, secret scan, Docker build and image scan. Jobs run in parallel, and only for the parts of the repo that changed.

**Docker:** multi-stage builds, a non-root user, and pinned base images. The API and worker share one image with different start commands. In daily development the API and web run directly on your Mac for fast reloads, and only supporting services run in containers.

**Observability:** structured JSON logs, traces from browser to database to model, and three numbers to watch: error rate, response time, and AI cost per user.

---

## 10. Build phases

Each phase ends with something that works. I have not given dates because they depend on your hours per week and on who writes the code (questions Q7 and Q10).

### Phase 0: Foundations
**Build:** repo layout, Makefile, local services, a "hello" page calling a `/health` endpoint through the generated client, CI, Dockerfiles, first decision records.
**Done when:** a clean clone starts with `make setup && make dev`, and a pull request shows every check passing.
**You learn:** monorepos, containers, CI, API contracts.

### Phase 1: Login and folders
**Build:** sign up, email verification, login, password reset, token checks in the API, row-level security, folder management.
**Done when:** the cross-user test suite proves user A cannot see or change anything of user B's.
**You learn:** sessions and tokens, public-key signatures, authorization, migrations, transactions.

### Phase 2: Photos and items
**Build:** camera capture, signed uploads, background worker, metadata stripping, resizing, item editing, folder grid.
**Done when:** an iPhone photo containing GPS data is uploaded and no stored copy contains it, and killing the worker mid-job loses nothing.
**You learn:** queues, retries, idempotency, object storage, state machines.

### Phase 3: Ranking
**Build:** the algorithm as pure Python, ranking sessions, comparison screen, scores and tiers, re-ranking and removal.
**Done when:** property tests pass across thousands of random sequences, and two simultaneous rankings cannot corrupt a folder.
**You learn:** algorithms in a real product, concurrency, locking.

### Phase 4: First AI feature
**Build:** model gateway, spend limits, `ai_runs` logging, tracing, photo autofill, and a first eval on about 30 labeled photos.
**Done when:** you can state autofill accuracy and cost per photo for at least two models.
**You learn:** structured outputs, vision, AI cost control, evals.

### Phase 5: The assistant
**Build:** steps 2 to 5 of the learning path, the streaming endpoint, the chat screen.
**Done when:** your chocolate question works, and both release-blocking checks in 7.5 are at 100%. **This completes the MVP.**
**You learn:** agent loops, tool design, streaming, grounding.

### Phase 6: Better retrieval and hardening
**Build:** steps 6 to 8 of the learning path, injection tests, a load test, a written threat model.
**Done when:** a results table shows whether each search method beat the baseline, and you chose a model from that evidence.
**You learn:** embeddings, hybrid search, experiments, performance.

### Phase 7: Deploy
**Build:** web on Vercel, database on hosted Supabase, API and worker on a container host, staging and production environments, automated deploys.
**Notes:** Vercel can run FastAPI, but functions stop after 300 seconds on the free plan, so the always-on worker needs a container host. Vercel's free plan is for personal, non-commercial use. Supabase's free projects pause after a week without activity.

### Phase 8: Social (after the MVP)
**Build:** public profiles, follow or friend, sharing a folder (view only), seeing a friend's tiers, reporting and blocking, abuse limits on sign-up and uploads.
**Done when:** visibility rules have cross-user tests for every combination of owner, friend, stranger and logged-out visitor, in both the API and row-level security.
**You learn:** authorization models, privacy by default, abuse prevention.

### Later
Expo mobile app using the same API, suggestions for new things, duplicate detection from photos, an MCP server so other AI apps can query your preferences, and a learned preference model.

---

## 11. Local setup

Found on this Mac: Node 24.12, Docker 29.9 (installed, not running), git, and `gh` (signed in). Missing: pnpm, uv, Java. The Apple M4 Pro with 24 GB of memory is plenty for all of this.

**Before Phase 0**

1. Open Docker Desktop.
2. Install uv with `brew install uv`. It also installs its own Python, which avoids a certificate problem I hit with the system Python 3.14.0.
3. Install pnpm with `brew install pnpm`. (`corepack enable` would need admin rights on this Mac.)
4. Update Node to the latest 24.x. Yours is about a year of patches behind.

**Before Phase 4**

1. Set up Claude API access. The simplest way on your own machine is `ant auth login` (install with `brew install anthropics/tap/ant`), a browser sign-in to a Claude Console account, which is separate from claude.ai. An API key in `.env` also works, and you will need one for containers and deployment.
2. If Claude Code ever warns that its own `/login` is expiring or has ended, run `/login` before continuing. Otherwise it can switch to the Console sign-in without asking, which sends the conversation to that organization and bills it.
3. The Claude API has no free tier, and the smallest credit purchase is $5. Max, Ultra and Team plans include monthly API credits you can claim.
4. Set a monthly spend limit in the Console as a backstop to the limits in the app.
5. Voyage keys, needed from Phase 6, are now created in a MongoDB Atlas account.

---

## 12. Risks and open checks

| Item | What to do |
|---|---|
| Scope is large for one person | Phases 0–5 are the MVP. Everything in 6 and beyond can wait |
| Two languages slow you down | The generated client removes most friction. Going TypeScript-only is the fallback |
| Queueing a job in the same transaction through async SQLAlchemy | Procrastinate documents this for a direct psycopg connection. Confirm it with a small test early in Phase 2 |
| Keeping Supabase sessions in HttpOnly cookies | Confirm in Phase 1 that a server-only session flow works with its library, which is still pre-1.0 |
| Signed upload link lifetime | Not stated on the page I read. Check in Phase 2 |
| iPhone HEIC photos | Claude accepts JPEG, PNG, GIF and WebP only, so the worker must convert them |
| Phoenix's future | Its maker, Arize, agreed in August to be acquired by Dynatrace. Using OpenTelemetry keeps you portable |
| Model prices and versions change | They live in config, and evals make switching safe |

---

## 13. Clarification questions

These are facts only you know. Short answers are fine, and the default applies to anything you skip.

| # | Question | Default | What it affects |
|---|---|---|---|
| Q1 | **Who is it for:** just you, friends, or the public? Is anything social, such as sharing folders or seeing friends' rankings? | **Answered: public, with social features** (Phase 8) | Data model, access rules, privacy work |
| Q2 | **Should it recommend only things you have logged,** or new things too? | Only your own items | New things need web search or a product catalog, which is a much larger system |
| Q3 | **Are folders all generic,** or do some need their own fields, such as flavor for candy or location for restaurants? | Generic, with AI-suggested attributes | Item schema, forms |
| Q4 | **Does "Beli-style" mean the "which did you prefer?" comparisons,** or would a plain score do? | **Answered: comparisons** | Choice D3 and all of Phase 3 |
| Q5 | **Should AI identify the item from the photo,** or will you always label it yourself? | AI suggests, you confirm | Phase 4. Also whether photos go to an AI provider, with location data removed |
| Q6 | **Should chat remember things?** Nothing, the current conversation, or your tastes over months? | The current conversation, with past chats saved | Chat storage, prompt size, cost |
| Q7 | **What do you already know,** and how many hours a week do you have? Python, TypeScript, SQL, Docker? | **Answered: comfortable in one language**, newer to backend, Docker and CI. Hours per week still open | Pace, and how much I explain |
| Q8 | **What can you spend per month** on AI and, later, hosting? Do you have Claude API access or a paid Claude plan? | $10 for AI. Local development has no hosting cost | Model choice (7.4) and D13 |
| Q9 | **Is a phone-friendly web app enough at first,** or is a native app a firm goal? | Web first | When the Expo app starts |
| Q10 | **How much code do you want to write yourself?** | **Answered: the default.** I build the routine parts. You write the ranking, the agent loop and the evals, and I review | How every phase runs |
| Q11 | **What is this for:** a portfolio, a certain kind of job, or a real product? | Portfolio quality | Choice D2 especially |
| Q12 | **App name, and a public or private GitHub repo?** | **Answered:** "prefs", [public repo](https://github.com/seenmanatee/prefs), MIT | Phase 0 |
| Q13 | **Must social features be in the first release,** or is Phase 8 (right after the MVP) fine? | Phase 8 | Whether the MVP (Phases 1–5) takes noticeably longer |

---

## 14. Design choices for you to make

These are engineering decisions, and they are yours. The rest of this plan is written as if you picked every default, but a choice is only settled once it has a decision record.

**How to use this section:** choose an option and write two or three sentences on why, including what you gave up. That becomes a decision record in `docs/adr/`. Disagreeing with a default is a good outcome if you can defend it. D1, D2, D5, D6 and D7 are decided, which is everything Phase 1 needs.

| # | Choice | Default | Status |
|---|---|---|---|
| D1 | Service boundaries | Separate web app and API, with the API as one modular codebase | **Decided: default.** [Record](adr/0001-service-boundaries.md) |
| D2 | Backend language | Python with FastAPI | **Decided: default.** [Record](adr/0002-backend-language.md) |
| D3 | Rating method | Pairwise, placed by binary search | Open, decide before Phase 3 |
| D4 | Tier rules | Fixed cutoffs, calculated on read | Open, decide before Phase 3 |
| D5 | Items and folders | One folder per item | **Decided: many folders, ranked per folder.** [Record](adr/0004-items-in-many-folders.md) |
| D6 | Authentication | Supabase Auth | **Decided: default.** [Record](adr/0003-authentication.md) |
| D7 | Where access rules are enforced | API code and the database | **Decided: default.** [Record](adr/0005-access-control-in-api-and-database.md) |
| D8 | Photo uploads | Direct to storage, validated afterwards | Open, decide before Phase 2 |
| D9 | Photo labeling | Background queue, stored in Postgres | Open, decide before Phase 2 |
| D10 | Assistant's answer format | Item IDs plus short text | Open, decide before Phase 5 |
| D11 | Retrieval | SQL first, then measure whether vectors help | Open, decide before Phase 5 |
| D12 | Agent loop | Hand-written once, then a framework | Open, decide before Phase 5 |
| D13 | Quality gate and spend cap | Strict on facts, lenient on style, $0.50 per user per day | Open, decide before Phase 4 |

### D1. Where do you draw the service boundaries?

| Option | You gain | You give up |
|---|---|---|
| One Next.js full-stack app | Least setup, one deploy, shared types | A future mobile app depends on your web app, and AI code must be TypeScript |
| **Web app + one modular API (default)** | A clean API for web and mobile, clear module boundaries | Two deploys, and a contract to keep in sync |
| Microservices | Independent scaling and deploys | Network failures and distributed data, for problems you do not have |

**Switch if** you want the fastest possible demo. Then take the first option.

### D2. Which backend language?

| Option | You gain | You give up |
|---|---|---|
| **FastAPI, Python (default)** | Deepest AI and evaluation tooling | A second language in the repo |
| NestJS, TypeScript | One language, strong structure | A thinner AI evaluation and data ecosystem |
| Spring Boot, Java | Enterprise patterns, the JVM | Fewer AI examples, most setup |

**Switch if** your answer to Q11 is Java-heavy backend roles.

### D3. How does a rating work?

| Option | You gain | You give up |
|---|---|---|
| Raw 1–10 score | One tap, simple to build | Scores drift over time and bunch around 7 and 8 |
| **Pairwise with binary search (default)** | A consistent order in few questions: at most 7 for 100 items | One wrong answer misplaces an item until you re-rank it |
| Elo-style rating | Tolerates contradictions and improves with more answers | Needs many more comparisons, and scores shift without an obvious reason |

**Worth noticing:** if you store every comparison, you can move from the second option to the third later without losing data. The reverse is not true of raw scores.

### D4. What makes something an S?

| Option | You gain | You give up |
|---|---|---|
| **Fixed cutoffs on the score (default)** | Easy to explain, and a disliked item can never be an S | See the catch below |
| Percentiles within the folder | Every folder has a spread of tiers | The best of a bad folder still gets an S |
| Cutoffs set by the user | Matches how people make tier lists | More interface, more edge cases |

**The catch:** if D3 is pairwise, scores come from position. Fixed cutoffs then act like percentiles *within the "liked" group*: in my simulation about a third of liked items were always S. If you want S to be rare, raise the cutoff or let users set it.

Calculating tiers on read means they can never be out of date. Storing them would be faster, but folders are small enough that it does not matter.

### D5. Can an item live in several folders?

| Option | You gain | You give up |
|---|---|---|
| **One folder (default)** | Simple rules, and one rank per item | Nerds cannot be in both "Candy" and "Movie snacks" |
| Many folders, rating on the item | Flexible filing | A rank only means something relative to a list, so this conflicts with pairwise rating |
| Many folders, rating on the item–folder pair | Correct and flexible | You rank the same item several times |

**Cheap insurance:** key the `rankings` table on item *and* folder from the start. Moving from the first option to the third is then a small migration.

### D6. Who handles authentication?

| Option | You gain | You give up |
|---|---|---|
| **Supabase Auth (default)** | Runs locally, users live in your Postgres, works for web and mobile | Some lock-in, and less control over the flow |
| Better Auth, a library in your app | Full control, sessions in your own tables | It is TypeScript, so it pairs awkwardly with a Python API |
| Clerk, fully managed | Fastest, polished screens | Users live on their servers, and you learn the least |

**Not an option:** writing your own password hashing or token signing. **Switch if** D1 is a single Next.js app. Better Auth then becomes a strong choice.

### D7. Where are access rules enforced?

| Option | You gain | You give up |
|---|---|---|
| API code only | Simple to read, test and debug | One forgotten filter leaks data |
| Database only (row-level security) | Cannot be skipped by a careless query | Harder to test and debug |
| **Both (default)** | Two independent layers | Rules exist in two places and must agree |

### D8. How do photos reach storage?

| Option | You gain | You give up |
|---|---|---|
| Through the API | You can reject bad files before storing them | The API carries every byte, and Vercel functions cap requests at 4.5 MB by default |
| **Direct, with a signed URL (default)** | Fast, and the API stays light | Files arrive *unchecked*, so you need a pending state, validation afterwards, and cleanup of abandoned uploads |

### D9. When does photo labeling run?

| Option | You gain | You give up |
|---|---|---|
| During the request | Simplest, with an immediate result | You wait on the model, and an outage blocks saving |
| **Background job, queue in Postgres (default)** | Saving always works, and the job is queued in the same transaction as the data | Retries mean a job can run twice, so it must be safe to repeat |
| Background job, queue in Redis | Higher throughput, very common in industry | Data and job can disagree if one write fails |
| Workflow engine (Temporal, DBOS) | Durable multi-step processes | A lot of machinery for two or three steps |

### D10. What does the assistant return?

| Option | You gain | You give up |
|---|---|---|
| Free text | Natural, and streams word by word | It can invent items or misstate ranks, and is hard to test |
| **Item IDs plus short text (default)** | The server fills in the facts, so answers can be checked by code | Less free-flowing, and the result appears in one step |
| Text with item references inside it | Natural and mostly checkable | You must parse and verify every reference |

### D11. How does the assistant find items?

| Option | You gain | You give up |
|---|---|---|
| Put the whole folder in the prompt | Nothing to build, and the model sees everything | Cost grows with folder size |
| **SQL tools first (default)** | Exact, cheap, and right for "my top three" | Misses fuzzy requests such as "something like that sour one" |
| Vector search | Finds items by meaning | Poor at exact order and filters, and another pipeline to maintain |
| SQL and vectors merged | Covers both | Most complex, and needs tuning |

**Make this an experiment.** Use the first option as the baseline, and add each layer only if it wins on your test set.

### D12. Who owns the agent loop?

| Option | You gain | You give up |
|---|---|---|
| Hand-written only | Full understanding and control | You also maintain retries, streaming and tracing |
| **Hand-written once, then Pydantic AI (default)** | You can judge what the framework does for you | Some throwaway code |
| LangGraph | Explicit steps, with pause and resume | Extra concepts for what is currently one loop |
| Hosted agent (Claude Managed Agents) | Least to operate | Tied to one provider, and it hides the part you want to learn |

### D13. What blocks a merge, and what is the spend limit?

**Quality gate**

| Option | You gain | You give up |
|---|---|---|
| Never block, only report | No friction | Quality slips unnoticed |
| **Block on facts, warn on style (default)** | Firm where code can judge, flexible elsewhere | You have to read the warnings |
| Block on every score | Strictest | Model output varies, so good changes fail at random |

Default rules: invented items, another user's items, or a wrong order block at anything below 100%. Other scores raise a warning when they fall. With about 50 test questions, one answer moves a score by 2 points, so a small dip is noise.

**Spend limit.** Questions per day at each cap, using the estimates in 7.4:

| Cap per user per day | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|
| $0.10 | 58 | 2 | 1 |
| **$0.50 (default)** | 294 | 14 | 7 |
| $2.00 | 1,176 | 58 | 29 |

The default also has a $10 monthly cap for the whole app, which is about 147 Opus questions. You also need to decide **what happens at the limit**: show an error, switch to a cheaper model, or fall back to plain search. I suggest plain search, because it keeps the app useful at no AI cost.

---

## 15. Sources

Package versions came directly from the npm, PyPI, GitHub and Docker Hub registries. Where only blogs or vendor comparisons were available, I treated them as opinion.

**Web and auth:** [Next.js blog](https://nextjs.org/blog) · [Next.js December 2026 security release](https://nextjs.org/blog/december-2026-security-release) · [Vercel acquires Better Auth](https://vercel.com/blog/vercel-acquires-better-auth) · [Supabase signing keys](https://supabase.com/docs/guides/auth/signing-keys) · [Supabase uploads](https://supabase.com/docs/guides/storage/uploads/standard-uploads) · [Supabase pricing](https://supabase.com/pricing) · [Vercel function limits](https://vercel.com/docs/functions/limitations)

**Backend and data:** [pgvector changelog](https://github.com/pgvector/pgvector/blob/master/CHANGELOG.md) · [Supabase hybrid search](https://supabase.com/docs/guides/ai/hybrid-search) · [Procrastinate: external connections](https://procrastinate.readthedocs.io/en/stable/howto/production/external_connection.html) · [arq maintenance notice](https://github.com/python-arq/arq/issues/510) · [Spring AI 2.0](https://spring.io/blog/2026/06/12/spring-ai-2-0-0-GA-available-now/)

**AI:** [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) · [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing) · [Choosing a Claude model](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) · [Claude vision](https://platform.claude.com/docs/en/build-with-claude/vision) · [Embeddings](https://platform.claude.com/docs/en/build-with-claude/embeddings) · [Voyage pricing](https://www.mongodb.com/docs/voyageai/management/billing/) · [Pydantic AI](https://pydantic.dev/docs/ai/overview/) · [Langfuse self-hosting](https://langfuse.com/self-hosting) · [Phoenix self-hosting](https://arize.com/docs/phoenix/self-hosting)

**Security:** [OWASP LLM Top 10 2026 overview](https://www.invicti.com/blog/web-security/owasp-llm-top-10-2026-whats-new) · [Trivy advisory](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)

**Ranking:** [Open-source Beli-style prototype](https://github.com/hansonhqma/reel-club/pull/6) · [Restaurant ranking apps compared](https://crumble.me/guides/restaurant-ranking-apps)
