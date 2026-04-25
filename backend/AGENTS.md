# Backend Guide

This directory contains the FastAPI backend for the project management MVP.

## Current responsibilities

- Serve the statically exported frontend at `/`
- Expose health and sample API endpoints
- Handle MVP login/logout with a session cookie
- Expose the authenticated board API
- Expose the authenticated AI chat API
- Validate structured AI responses before returning optional board updates
- Initialize SQLite storage automatically
- Seed a default board for new users

## Important files

- `app/main.py`
  FastAPI app setup, session middleware, auth endpoints, board endpoints, and static frontend serving.
- `app/db.py`
  SQLite initialization and persistence helpers for users and boards.
- `app/board_schema.py`
  Pydantic models for the persisted board payload shape.
- `app/openrouter.py`
  OpenRouter client, prompt construction helpers, and structured AI response parsing.
- `app/ai_schema.py`
  Pydantic models for AI request history, response payloads, and structured model output.
- `app/default_board.py`
  Backend copy of the default board seed data.
- `tests/test_app.py`
  Backend tests covering health, auth, database creation, default board seeding, board reads, board writes, invalid payload handling, and AI connectivity behavior.

## API endpoints

- `GET /api/health`
  Health check.
- `GET /api/message`
  Sample scaffolding endpoint kept from Part 2.
- `GET /api/auth/session`
  Returns current session state.
- `POST /api/auth/login`
  Accepts hardcoded MVP credentials.
- `POST /api/auth/logout`
  Clears the session.
- `GET /api/board`
  Returns the signed-in user's board, creating the user and default board if needed.
- `PUT /api/board`
  Replaces the signed-in user's board with a validated payload.
- `POST /api/ai/chat`
  Sends board context plus chat history to OpenRouter and returns assistant text with an optional validated full-board update.

## Persistence notes

- Default database path: `backend/data/pm.sqlite3`
- The backend creates the data directory and database file automatically.
- The board is stored as one JSON blob per user.
- The backend currently supports one board per user.
- The AI route expects `OPENROUTER_API_KEY` in the environment and fails clearly when it is missing.
- The AI route does not persist board changes yet; it only returns an optional updated board payload for the frontend to apply later.

## Guidance

- Keep the board contract aligned with the frontend `BoardData` shape.
- Prefer whole-board reads and writes for the MVP.
- Keep AI responses structured and validate any returned board before trusting it.
- Do not add migrations or a more normalized schema unless a later plan step requires it.
