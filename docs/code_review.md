# Code Review — Kanban Board with AI Chat

**Reviewed:** 2026-05-16  
**Scope:** Full repository — backend, frontend, infrastructure, tests  
**Branch:** main (58890fb)

---

## Executive Summary

This is a well-structured single-user Kanban board MVP with an AI chat integration. The code is clean, the separation of concerns is good, the test coverage is solid, and the TypeScript/Pydantic type system is used effectively throughout. The main weaknesses are **two security issues that need immediate action** (credentials in source and no data persistence in Docker), plus several smaller quality items worth addressing before the project grows.

---

## Critical — Fix Immediately

### 1. Password displayed in plain text on the login screen

**File:** `frontend/src/components/AuthApp.tsx:190-200`

The login form pre-fills the credentials AND renders them below the form in a visible hint box:

```tsx
<p>Username: <span>Frank</span></p>
<p>Password: <span>Harbor!Slate47Mint</span></p>
```

Anyone who opens the app in a browser can see the password. Even for a local-only MVP this is unnecessary — remove the credentials hint box entirely.

**Action:** Delete the `<div>` hint block at lines 190–201. The fields are already pre-filled.

---

### 2. Session secret falls back to a known default

**File:** `backend/app/main.py:34`

```python
secret_key=os.getenv("SESSION_SECRET", "dev-session-secret"),
```

If `SESSION_SECRET` is not set, sessions are signed with a public, well-known string. Any attacker who knows this can forge session cookies. The app should refuse to start if the secret is absent.

**Action:**

```python
secret_key = os.environ["SESSION_SECRET"]  # KeyError if unset → fail fast
```

Add `SESSION_SECRET` to `.env` and to `docker-compose.yml`'s env documentation.

---

### 3. SQLite data is not persisted across Docker restarts

**File:** `docker-compose.yml`

The compose file has no volume mount. Every `docker compose down` destroys the database, losing the user's board.

**Action:** Add a named volume:

```yaml
services:
  app:
    volumes:
      - kanban-data:/app/backend/data

volumes:
  kanban-data:
```

---

## High Priority

### 4. Hardcoded credentials in backend source

**File:** `backend/app/main.py:20-21`

```python
VALID_USERNAME = "Frank"
VALID_PASSWORD = "Harbor!Slate47Mint"
```

These are committed to version control. If this repo is ever pushed to GitHub (or any remote), the password is public.

**Action:** Move to environment variables:

```python
VALID_USERNAME = os.environ.get("APP_USERNAME", "Frank")
VALID_PASSWORD = os.environ["APP_PASSWORD"]
```

Add `APP_PASSWORD` to `.env`. Rotate the current password once it is no longer in source.

---

### 5. No CSRF protection on state-mutating endpoints

**File:** `backend/app/main.py`

`PUT /api/board`, `POST /api/auth/logout`, and `POST /api/ai/chat` all mutate state and rely solely on the session cookie for auth. Without CSRF tokens, a malicious page on another origin could submit those requests from the user's browser. The CORS config (`allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"]`) helps but does not protect against same-browser form submissions.

**Action (MVP-appropriate):** Add `SameSite=Strict` to the session cookie:

```python
app.add_middleware(
    SessionMiddleware,
    secret_key=...,
    same_site="strict",   # changed from "lax"
    https_only=False,
)
```

---

### 6. No confirmation before deleting a card

**File:** `frontend/src/components/KanbanCard.tsx:96-101`

The delete button fires immediately on click with no undo or confirmation. One misclick permanently destroys a card (the save queue persists the deletion within seconds).

**Action:** At minimum, require a double-click or show a `window.confirm`. A better approach is to keep a "soft delete" for one save cycle so the user can undo before the request fires.

---

## Medium Priority

### 7. `init_db()` called redundantly on every board read/write

**File:** `backend/app/db.py:65, 86`

`init_db()` is called at the top of both `get_or_create_board` and `save_board`. It is already called once in the FastAPI lifespan handler (`main.py:27`), so these extra calls run `CREATE TABLE IF NOT EXISTS` on every request — wasteful, and masks the fact that initialisation is already handled at startup.

**Action:** Remove the `init_db()` calls from `db.py:65` and `db.py:86`.

---

### 8. Chat history is unbounded

**File:** `frontend/src/components/PersistentKanbanBoard.tsx:128`

```ts
history: chatMessages.map(({ role, content }) => ({ role, content })),
```

Every AI request sends the full conversation history. In a long session this grows without limit, inflating token usage and eventually hitting the model's context window. There is no cleanup mechanism.

**Action:** Cap history at the most recent N turns (e.g. last 10 messages):

```ts
history: chatMessages.slice(-10).map(({ role, content }) => ({ role, content })),
```

---

### 9. No max-length validation on user-supplied strings

**Files:** `backend/app/board_schema.py`, `backend/app/ai_schema.py`

`CardPayload.title`, `CardPayload.details`, `ColumnPayload.title`, and `AIChatRequest.message` have no length limits. A user (or the AI) could submit arbitrarily large strings that get stored in SQLite and sent back to the AI on every request.

**Action:** Add `max_length` constraints in Pydantic:

```python
# board_schema.py
title: str = Field(max_length=200)
details: str = Field(max_length=2000)

# ai_schema.py
message: str = Field(min_length=1, max_length=4000)
```

---

### 10. Retry logic only handles one specific error code

**File:** `backend/app/openrouter.py:182-183`

```python
def should_retry_without_strict_schema(exc: OpenRouterRequestError) -> bool:
    return exc.status_code == 404 and "requested parameters" in str(exc)
```

Transient errors (network timeouts, OpenRouter 500s, rate-limit 429s) are not retried. The 30-second `httpx.Client(timeout=30.0)` timeout is also synchronous and blocks an event loop thread for the duration of the call.

**Action (minimal):** Extend the retry condition or add a simple retry for 5xx responses. **Action (proper):** Switch `send_openrouter_request` to use `httpx.AsyncClient` so FastAPI can handle other requests while waiting.

---

### 11. `KanbanBoard` maintains both internal and controlled state simultaneously

**File:** `frontend/src/components/KanbanBoard.tsx:50-53`

```tsx
const [internalBoard, setInternalBoard] = useState<BoardData>(() => initialData);
const board = controlledBoard ?? internalBoard;
```

The component supports two modes (controlled and uncontrolled) which is a known React anti-pattern that makes the component harder to reason about. In practice it is always used in controlled mode (via `PersistentKanbanBoard`), so the internal state is dead code.

**Action:** Remove `internalBoard` state and make `board` and `onBoardChange` required props. Update `updateBoard` accordingly.

---

### 12. Misleading UI copy

**File:** `frontend/src/components/PersistentKanbanBoard.tsx:183`

```
"Pulling your latest board from local storage."
```

The board is fetched from a backend API, not from local storage. This will confuse users troubleshooting a load failure.

**Action:** Change to "Fetching your board from the server."

---

### 13. Dockerfile has no health check

**File:** `Dockerfile`

There is no `HEALTHCHECK` directive. Docker and any orchestrator using this image cannot detect if the app has started or crashed.

**Action:**

```dockerfile
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"
```

---

## Low Priority / Observations

### 14. `createId` uses `Math.random()`

**File:** `frontend/src/lib/kanban.ts:164-168`

```ts
const randomPart = Math.random().toString(36).slice(2, 8);
```

`Math.random()` is not cryptographically random and produces only ~6 characters (about 2 billion values). For a single-user local app the collision risk is negligible, but if this ever goes multi-user this should switch to `crypto.randomUUID()`.

---

### 15. Test suite repeats the same setup boilerplate

**File:** `backend/tests/test_app.py`

Every test manually calls:
```python
monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
```

This is 20+ identical lines. Extract it into a `pytest` fixture to keep tests focused on what they actually test.

**Action:**

```python
@pytest.fixture(autouse=True)
def isolated_db(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
```

---

### 16. `test_root_serves_html` is fragile in CI

**File:** `backend/tests/test_app.py:32-38`

This test passes only if the static directory exists (i.e. the frontend has been built). In a clean CI checkout without running `npm run build` first, the `StaticFiles` mount at `main.py:153` will fail and `GET /` will 404 or 500.

**Action:** Either skip this test when the static dir is absent, or add a CI step that builds the frontend before running backend tests.

---

### 17. `DEFAULT_OPENROUTER_APP_URL` is hardcoded to localhost

**File:** `backend/app/openrouter.py:14`

```python
DEFAULT_OPENROUTER_APP_URL = "http://localhost:8000"
```

This ends up as the `HTTP-Referer` header sent to OpenRouter (line 98). It is not a routing concern, just metadata OpenRouter uses for analytics. Since it is already overridable via `OPENROUTER_APP_URL`, this is low impact, but the default makes it obvious the app was not deployed when OpenRouter examines its logs.

---

### 18. `docker-compose.yml` has no restart policy

**File:** `docker-compose.yml`

If the container crashes, it will not restart automatically.

**Action:** Add `restart: unless-stopped` to the service definition.

---

## What Is Working Well

- **Board schema validation** (`board_schema.py`) is thorough: duplicate column IDs, orphaned cards, cards appearing in multiple columns, and key-to-id mismatches are all caught at the Pydantic layer before anything touches the database.
- **Backend test coverage** is excellent. The 13 tests cover happy paths, auth enforcement, invalid payloads, the strict-schema retry flow, AI output repair, and API-key-missing errors — all without hitting real external services.
- **Save queue** (`PersistentKanbanBoard.tsx:76-102`) sequences saves correctly even when multiple edits arrive quickly, and tracks pending count precisely to set the "Saving..." indicator.
- **AI retry logic** for models that do not support strict JSON schema (openrouter.py:236-248) is a thoughtful fallback that keeps the feature working across a wider set of providers.
- **Session expiry handling** propagates from both the board load and AI chat paths back to the login screen cleanly.
- **Drag-and-drop collision detection** (`KanbanBoard.tsx:31-38`) correctly prefers pointer-within hits before falling back to closest-corners, which gives better UX when dragging over densely packed columns.
- **Accessibility basics** are present: `aria-label` on inputs, `role="log"` on the chat pane, `role="alert"` on error messages, `role="status"` on the AI thinking indicator.

---

## Action Plan (Prioritised)

| # | Action | File(s) | Effort |
|---|--------|---------|--------|
| 1 | Remove password hint box from login screen | `AuthApp.tsx:190-201` | 5 min |
| 2 | Fail fast when `SESSION_SECRET` is unset | `main.py:34` | 5 min |
| 3 | Add Docker volume for SQLite data | `docker-compose.yml` | 5 min |
| 4 | Move hardcoded credentials to env vars | `main.py:20-21` | 15 min |
| 5 | Change session cookie to `SameSite=Strict` | `main.py:35` | 2 min |
| 6 | Add delete confirmation to card | `KanbanCard.tsx` | 20 min |
| 7 | Remove redundant `init_db()` calls | `db.py:65, 86` | 5 min |
| 8 | Cap chat history at last 10 messages | `PersistentKanbanBoard.tsx:128` | 5 min |
| 9 | Add `max_length` to Pydantic fields | `board_schema.py`, `ai_schema.py` | 15 min |
| 10 | Fix "local storage" copy | `PersistentKanbanBoard.tsx:183` | 2 min |
| 11 | Add `HEALTHCHECK` to Dockerfile | `Dockerfile` | 5 min |
| 12 | Add `restart: unless-stopped` to compose | `docker-compose.yml` | 2 min |
| 13 | Extract shared DB fixture in tests | `tests/test_app.py` | 10 min |
| 14 | Remove dead internal-board state from `KanbanBoard` | `KanbanBoard.tsx:50-53` | 20 min |
