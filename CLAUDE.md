# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Kanban board web app with AI chat integration. Single user (Frank), single board per user, runs in Docker locally. The FastAPI backend serves the static Next.js frontend build at `/`.

## Commands

### Frontend (run from `frontend/`)
```
npm run dev          # dev server
npm run build        # static export to out/
npm run lint         # ESLint
npm run test         # Vitest unit tests (once)
npm run test:unit:watch  # Vitest watch mode
npm run test:e2e     # Playwright e2e tests
npm run test:all     # unit + e2e
```

### Backend (run from `backend/`)
```
pytest               # run all tests
```

### Docker (run from project root)
```
scripts/start.bat    # Windows
scripts/stop.bat     # Windows
```

The `.env` file in the project root must contain `OPENROUTER_API_KEY`.

## Architecture

### Component Hierarchy (frontend/src/components/)

```
AuthApp               — session check on mount; renders login form or board
  PersistentKanbanBoard — loads/saves board via API; holds AI chat state
    KanbanBoard         — all drag-and-drop UI (dnd-kit); purely presentational
      KanbanColumn
        KanbanCard
    AIChatSidebar       — AI chat; receives board state, sends mutations up
```

- `AuthApp` and `PersistentKanbanBoard` own state; `KanbanBoard` is controlled via props.
- Board saves are queued async after every user edit (`PUT /api/board` with full board payload — no fine-grained CRUD).
- AI responses may include board mutation instructions that `PersistentKanbanBoard` applies to local state.

### API Layer (frontend/src/lib/api.ts)

Typed HTTP client for all endpoints. Auto-redirects to login on 401.

| Method | Path | Purpose |
|--------|------|---------|
| GET/POST | `/api/auth/session` | Session check |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/board` | Fetch board |
| PUT | `/api/board` | Save board (whole payload) |
| POST | `/api/ai/chat` | AI chat with board context |

### Board Data Model (frontend/src/lib/kanban.ts)

Normalized schema: flat `columns` array + `cards` object keyed by card ID. Columns reference card IDs via a `cardIds` array. `createId(prefix)` generates IDs.

### Backend (backend/app/)

- `main.py` — FastAPI app, all routes, session middleware, CORS
- `db.py` — SQLite CRUD; users and boards created lazily on first request
- `board_schema.py` / `ai_schema.py` — Pydantic request/response models
- `openrouter.py` — OpenRouter client using model `openai/gpt-oss-120b:free`
- `default_board.py` — Seed data for new users

## Coding Standards

- No over-engineering. No extra features. Simplify always.
- No emojis anywhere.
- Identify root cause before fixing — prove with evidence, don't guess.
- Use latest idiomatic library APIs.
- Keep comments minimal; only add when the why is non-obvious.

## Color Scheme

- Accent Yellow: `#ecad0a`
- Blue Primary: `#209dd7`
- Purple Secondary: `#753991` (submit buttons)
- Dark Navy: `#032147` (headings)
- Gray Text: `#888888`
