# 0004. An item can live in many folders, ranked separately in each

- **Status:** accepted
- **Date:** 2026-12-24
- **Deciders:** seenmanatee
- **Plan choice:** D5

## Context

Things belong to more than one list: Nerds is a candy and a movie snack. Ranking is pairwise (Q4), and a pairwise rank only means something relative to the other items in the same list. So "where does an item live" and "what does its rank mean" have to be decided together.

## Decision

An item can be filed in any number of the owner's folders. Each item–folder pair has its own place in that folder's ranking. Filing Nerds into "Movie snacks" starts a separate ranking session there; its rank in "Candy" is unchanged.

In the data model this means a `folder_items` link table (item, folder, added_at) and a `rankings` table keyed on **(folder_id, item_id)**. The photo, label and notes belong to the item and are shared across its folders.

## Options considered

| Option | Gain | Give up |
|---|---|---|
| One folder per item | Simplest rules, one rank per item | Can't file the same thing in two lists |
| Many folders, one rating per item | Flexible filing | A single rank across unrelated lists is meaningless with pairwise rating |
| **Many folders, rank per item–folder pair** | Correct and flexible | You rank the same item once per folder; more joins |

## Consequences

- Removing an item from a folder deletes only that folder's ranking row; deleting the item removes it everywhere.
- The assistant's tools take a folder (or "all folders") and must say which folder a rank came from.
- Cross-user tests must cover the link table: user A can't file user B's item into A's folder, or A's item into B's folder.
- Comparisons are stored per folder, so history from one list never leaks into another.

## Revisit when

Most items end up in exactly one folder after real use, and the extra ranking sessions feel like a chore. Folding back to one folder is a data migration, not a redesign.
