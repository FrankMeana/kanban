# Backend Guide

This directory contains the FastAPI backend for the project management MVP.

## Current responsibilities

- Serve the statically exported frontend at `/`
- Expose health and sample API endpoints
- Handle MVP login/logout with a session cookie
- Expose the authenticated board API
- Initialize SQLite storage automatically
- Seed a default board for new users

## Important files

- `app/main.py`
  FastAPI app setup, session middleware, auth endpoints, board endpoints, and static frontend serving.
- `app/db.py`
  SQLite initialization and persistence helpers for users and boards.
- `app/board_schema.py`
  Pydantic models for the persisted board payload shape.
- `app/default_board.py`
  Backend copy of the default board seed data.
- `tests/test_app.py`
  Backend tests covering health, auth, database creation, default board seeding, board reads, board writes, and invalid payload handling.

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

## Persistence notes

- Default database path: `backend/data/pm.sqlite3`
- The backend creates the data directory and database file automatically.
- The board is stored as one JSON blob per user.
- The backend currently supports one board per user.

## Guidance

- Keep the board contract aligned with the frontend `BoardData` shape.
- Prefer whole-board reads and writes for the MVP.
- Do not add migrations or a more normalized schema unless a later plan step requires it.
