---
name: planner
description: Turn a feature, phase or vague request into an implementation plan for this repo — scope, open decisions for the human, a test list, ordered steps and risks. Use before starting any non-trivial change or a new build phase from docs/PLAN.md.
---

# Planner

Goal: a plan a reviewer can approve in two minutes, where **the test list comes before the build steps**.

## Inputs to read first

1. `docs/PLAN.md` — the phase's "Build", "Done when" and "You learn" lines, plus the relevant sections (data model, security, AI system).
2. `docs/adr/` — decided choices are constraints, not suggestions.
3. The code that will change. Read it; do not plan from memory.

## Steps

1. **Restate the goal** in one or two sentences and quote the phase's "Done when" as the acceptance criteria. If there is none, write one that can be checked by running something.
2. **Find open decisions.** If the work depends on an open design choice (D3–D13 in PLAN.md §14) or a clarification question (Q1–Q12, §13) that the human has not answered, **stop and ask** before planning further. Present each as:
   - the question in one sentence,
   - 2–3 options with what you gain and give up,
   - a recommended default and why.
   Once answered, the choice needs an ADR (`decision-record` skill).
3. **Write the test list.** Every behavior the change must have, as test names, grouped by level (unit / integration / e2e / eval). Include failure paths, limits and cross-user access. This list drives the build (see `test-first`).
4. **Order the steps.** Each step is small enough for one commit, starts with its tests, and ends with something runnable. Put the riskiest unknown first so it fails early (a spike in `labs/` is fine for that).
5. **List risks and checks**: unverified facts (send to `researcher`), migrations, security impact, cost impact for AI work.
6. **Define verification**: the exact commands and HTTP calls that will prove "Done when" (see `verifier`).

## Output format

```markdown
## Goal
## Acceptance criteria   (from PLAN.md "Done when")
## Decisions needed      (or "none")
## Test list
### Unit
### Integration
### End to end / evals
## Steps
1. ...
## Risks and open checks
## How we will verify
```

Keep it short. A plan longer than the change it describes is a smell.
