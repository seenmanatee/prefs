# Decision records

One short file per significant engineering choice: the context, what was chosen, what was given up, and when to look again. Accepted records are not rewritten. If a decision changes, add a new record that replaces the old one.

| # | Decision | Status |
|---|---|---|
| [1](0001-service-boundaries.md) | Separate web app and one modular API | Accepted |
| [2](0002-backend-language.md) | Python with FastAPI for the backend | Accepted |
| [3](0003-authentication.md) | Supabase Auth for login | Accepted |
| [4](0004-items-in-many-folders.md) | Items in many folders, ranked per folder | Accepted |
| [5](0005-access-control-in-api-and-database.md) | Access rules in both the API and the database | Accepted |

The options and trade-offs still to be decided are in [section 14 of the plan](../PLAN.md#14-design-choices-for-you-to-make).
