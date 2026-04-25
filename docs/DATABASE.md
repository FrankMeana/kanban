# Database Approach

This document defines the proposed SQLite schema for the MVP before backend CRUD work begins.

## Goals

- Keep the persistence layer simple.
- Support multiple users in the future.
- Support exactly one board per user for the MVP.
- Store the board in the same shape the frontend already uses.
- Avoid over-engineering before we have CRUD and AI flows in place.

## Proposed storage model

Use two tables:

- `users`
  Stores one row per logical user.
- `boards`
  Stores exactly one Kanban board per user as JSON text.

Why this shape:

- It keeps the current board model intact.
- It avoids splitting columns and cards into several tables before we need that complexity.
- It still gives us a real relational anchor for future multi-user behavior.

## Proposed schema

```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS boards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    board_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

Notes:

- `username` is unique so future multi-user support has a stable natural key.
- `user_id` is unique in `boards`, which enforces one board per user for the MVP.
- `board_json` is stored as text. The application will validate its shape before writing it.
- `created_at` and `updated_at` are stored as SQLite timestamp text using `CURRENT_TIMESTAMP`.

## Board JSON shape

The persisted JSON should match the frontend `BoardData` shape exactly:

```json
{
  "columns": [
    {
      "id": "col-backlog",
      "title": "Backlog",
      "cardIds": ["card-1", "card-2"]
    }
  ],
  "cards": {
    "card-1": {
      "id": "card-1",
      "title": "Align roadmap themes",
      "details": "Draft quarterly themes with impact statements and metrics."
    }
  }
}
```

That maps directly to the existing frontend types:

- `BoardData`
  - `columns: Column[]`
  - `cards: Record<string, Card>`
- `Column`
  - `id`
  - `title`
  - `cardIds: string[]`
- `Card`
  - `id`
  - `title`
  - `details`

## How user records work in the MVP

The current app authenticates with hardcoded credentials, so the database does not need to store passwords yet.

For the MVP:

- the session username is the source of identity
- the backend ensures a matching `users` row exists
- the first real username will be `Frank`

This means the `users` table is present now for future compatibility, even though auth is still fake.

## Default board creation flow

When a signed-in user first requests board data:

1. Read the username from the session.
2. Look up the user by username.
3. If the user does not exist, insert a `users` row.
4. Look up that user's board in `boards`.
5. If the board does not exist, insert one using the default board JSON derived from the current frontend seed data.
6. Return the board JSON to the caller.

This lets the database initialize lazily and keeps startup logic simple.

## Write behavior

For Part 6 and Part 7, the backend should:

- accept a full board payload that matches the frontend shape
- validate it before writing
- serialize it to JSON text
- replace the existing `board_json` for that user
- update `updated_at`

This is intentionally a whole-board write model, not a per-card CRUD model.

Why:

- the frontend already works with the whole board in memory
- the MVP only has one board per user
- it keeps the API and tests much smaller

## Database file location

Proposed default location:

- `backend/data/pm.sqlite3`

The backend should create:

- the `backend/data/` directory if it does not exist
- the SQLite file if it does not exist
- the tables if they do not exist

## Migration assumptions

For the MVP:

- use straightforward `CREATE TABLE IF NOT EXISTS` initialization
- do not introduce a migration framework yet
- keep schema changes manual and documented until the data model becomes more complex

If the project later grows beyond this MVP, that is the point to consider a real migration tool.

## Out of scope for this schema

Not included yet:

- password hashes
- multiple boards per user
- separate tables for columns or cards
- persisted AI chat history
- audit history for board changes

Those can be added later if the product proves it needs them.

## Recommendation

Proceed to Part 6 using:

- `users` table for identity anchoring
- `boards` table with one `board_json` blob per user
- lazy creation of both the user row and default board row

This is the simplest design that satisfies the current plan without painting us into a corner.
