---
name: decision-record
description: Write an Architecture Decision Record (ADR) in docs/adr/ when a significant engineering choice is made or reversed — one of the plan's design choices D1–D13, a new dependency with alternatives, or a change in approach. Use after the human picks an option.
---

# Decision record

An ADR captures **why** a choice was made, so a future reader (including you in six months) can tell whether the reasons still hold.

## When to write one

- The human answers an open design choice (D3–D13 in docs/PLAN.md §14).
- A new major dependency is added where real alternatives existed.
- A previous decision is reversed — write a new ADR that supersedes the old one; never rewrite history.

The human makes the decision. The agent drafts the record and the human should rewrite the rationale in their own words.

## Steps

1. Find the next number in `docs/adr/` (four digits: `0004-...`).
2. Create `docs/adr/NNNN-short-kebab-title.md` from the template below.
3. Add a row to `docs/adr/README.md`.
4. Update the choice's row in `docs/PLAN.md` §14 to "Decided" with a link.
5. If it supersedes an older ADR, set that one's status to `superseded by NNNN`.

## Template

```markdown
# NNNN. Title as a decision ("Use X for Y")

- **Status:** proposed | accepted | superseded by NNNN
- **Date:** YYYY-MM-DD
- **Deciders:** <name>

## Context
What problem forces a decision, and which constraints matter. Two to five sentences.

## Decision
What we will do, stated plainly.

## Options considered
| Option | Gain | Give up |
|---|---|---|

## Consequences
What becomes easier, what becomes harder, what we must now do.

## Revisit when
The concrete signal that would make us reconsider.
```

Keep it under a page. Link sources for any factual claim.
