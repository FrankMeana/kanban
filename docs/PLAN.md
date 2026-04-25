# Project Plan

This project will be built one part at a time. We only move to the next part after the current part is working and its tests pass.

Assumptions for the MVP:
- The frontend will be statically built and served by FastAPI.
- Login will use hardcoded credentials: `Frank` / `Harbor!Slate47Mint`.
- The backend will manage login state with a simple session cookie.
- SQLite will support multiple users, but each user will have exactly one board for this MVP.
- The board will be stored as JSON in SQLite with a minimal relational wrapper.
- The AI feature can create, edit, and move cards. Column renaming remains a user action unless later expanded.
- AI chat history can stay out of the database for the MVP unless a later step proves persistence is necessary.

Implementation decisions locked in through Part 7:
- Session auth uses FastAPI plus Starlette `SessionMiddleware` with a cookie-backed session.
- The persisted board API contract is whole-board read/write, not per-card CRUD:
  - `GET /api/board`
  - `PUT /api/board`
- Board payloads are validated against the frontend `BoardData` shape before being written.
- The default SQLite file path is `backend/data/pm.sqlite3`, with `DB_PATH` override support for tests or local experimentation.
- The backend lazily creates both the `users` row and the default `boards` row when an authenticated user first requests board data.
- The frontend persistence flow is split cleanly:
  - `AuthApp` owns auth state
  - `PersistentKanbanBoard` owns board loading and saving
  - `KanbanBoard` remains the reusable UI interaction layer
- Frontend saves are serialized client-side with a simple queued whole-board save model, and the UI surfaces lightweight save status feedback.

## Part 1: Plan

Goal: turn the high-level outline into an execution-ready plan and document the existing frontend.

Checklist:
- [x] Review root `AGENTS.md` and the current repository layout.
- [x] Review the existing frontend implementation and test setup.
- [x] Expand this plan so every part has concrete implementation tasks.
- [x] Add tests to run for each part.
- [x] Add success criteria for each part.
- [x] Add `frontend/AGENTS.md` describing the current frontend demo.
- [x] Confirm the user is comfortable with the planned sequence before starting scaffolding.

Tests:
- Manual review of `docs/PLAN.md` for completeness and clarity.
- Manual review of `frontend/AGENTS.md` against the actual frontend code.

Success criteria:
- `docs/PLAN.md` is detailed enough to execute without guessing the intended next step.
- `frontend/AGENTS.md` accurately describes the current Next.js app and test setup.

## Part 2: Scaffolding

Goal: prove the Docker, FastAPI, and script foundation works before integrating the real frontend.

Checklist:
- [x] Create a minimal Python backend in `backend/`.
- [x] Use `uv` for Python dependency management inside the container.
- [x] Add a FastAPI app with a health endpoint and one simple JSON API endpoint.
- [x] Add Docker assets needed to build and run the app locally.
- [x] Add start and stop scripts for Windows, macOS, and Linux in `scripts/`.
- [x] Serve a simple static HTML page from FastAPI at `/`.
- [x] Ensure the static page can call the sample API endpoint successfully.
- [x] Keep configuration minimal and local-first.

Tests:
- Backend unit or integration test for the health endpoint.
- Backend integration test for the sample JSON API endpoint.
- Manual test: build and run the Docker container locally.
- Manual test: open `/` and verify the page can call the API.

Success criteria:
- One command per platform starts the app locally.
- FastAPI serves a simple HTML page at `/`.
- The HTML page successfully calls a backend endpoint.
- The container runs without requiring manual setup beyond `.env`.

## Part 3: Add in Frontend

Goal: replace the placeholder HTML with the existing frontend demo, served by the backend.

Checklist:
- [x] Configure the frontend for static build output compatible with backend serving.
- [x] Add a build flow that produces frontend assets during container build.
- [x] Update FastAPI to serve the built frontend assets at `/`.
- [x] Preserve the current Kanban demo behavior and styling.
- [x] Wire the local scripts to build and run the integrated app.
- [x] Keep the frontend still runnable in isolation for local UI iteration if practical.

Tests:
- Frontend unit tests.
- Frontend Playwright tests.
- Manual test: run the integrated app and verify the Kanban board appears at `/`.
- Manual test: verify static assets load correctly when served by FastAPI.

Success criteria:
- Visiting `/` shows the current Kanban demo, not placeholder HTML.
- Existing frontend behavior still works after the static build changes.
- Frontend tests pass in the repo.

## Part 4: Add a Fake User Sign In Experience

Goal: gate access to the board behind a simple MVP login flow.

Checklist:
- [x] Add backend login and logout endpoints using hardcoded credentials.
- [x] Add backend session handling with a minimal cookie-based approach.
- [x] Add a frontend login screen for unauthenticated users.
- [x] Redirect or conditionally render the board only when authenticated.
- [x] Add logout UI.
- [x] Handle failed login with a simple user-facing error state.
- [x] Keep the flow intentionally small and understandable.

Tests:
- Backend tests for successful login, failed login, authenticated access, and logout.
- Frontend unit tests for the login form states.
- Frontend integration or e2e tests for login, reload, and logout behavior.

Success criteria:
- Unauthenticated visits to `/` show the login screen.
- `Frank` / `Harbor!Slate47Mint` grants access to the board.
- Invalid credentials do not grant access.
- Logout clears access and returns the user to the login view.

## Part 5: Database Modeling

Goal: define and document the persistence model before writing CRUD endpoints.

Checklist:
- [x] Propose a minimal SQLite schema for users and boards.
- [x] Store each user's board as JSON in SQLite.
- [x] Document how the JSON payload maps to the frontend board structure.
- [x] Document how a new database and default board are created if missing.
- [x] Document any migration assumptions for the MVP.
- [x] Keep the schema simple enough to support the current plan without over-engineering.
- [x] Get user sign-off on the database approach before starting Part 6.

Tests:
- Manual schema review.
- Manual review of the documentation against the frontend board shape.

Success criteria:
- The schema supports multiple users in the future.
- The schema supports exactly one board per user for the MVP.
- The database approach is documented in `docs/`.
- The structure is simple enough to implement in Part 6 without redesign.

## Part 6: Backend

Goal: make the board readable and writable through backend APIs backed by SQLite.

Checklist:
- [x] Add database initialization on app startup or first access.
- [x] Create the SQLite database automatically if it does not exist.
- [x] Add an authenticated endpoint to fetch the signed-in user's board.
- [x] Add an authenticated endpoint to replace or update the signed-in user's board.
- [x] Seed a default board for a user that has no saved board yet.
- [x] Validate incoming board payloads with clear schemas.
- [x] Keep API contracts aligned with the frontend board model.

Tests:
- Backend unit tests for database initialization and default board creation.
- Backend API tests for authenticated read and write operations.
- Backend API tests for unauthorized access and invalid payloads.

Success criteria:
- The database file is created automatically when absent.
- Authenticated users can read their board.
- Authenticated users can persist board changes.
- Invalid requests fail cleanly with predictable responses.

## Part 7: Frontend + Backend

Goal: switch the demo from in-memory state to real persisted state through the API.

Checklist:
- [x] Add a frontend data layer for loading the board from the backend.
- [x] Save column renames, card creation, card deletion, and card moves through the API.
- [x] Handle initial loading and error states simply.
- [x] Keep the UI responsive while persisting changes.
- [x] Ensure refreshing the page shows the saved board.
- [x] Ensure logging out and back in restores the saved board for that user.

Tests:
- Frontend unit tests for data loading and save flows where practical.
- Frontend integration or e2e tests covering load, mutate, refresh, logout, and relogin.
- Backend tests for compatibility with the frontend board payload.

Success criteria:
- Board changes survive page refresh.
- Board changes survive logout and login.
- The frontend no longer depends on hardcoded board state after load.
- The integrated tests cover the core persistence flows.

## Part 8: AI Connectivity

Goal: prove the backend can successfully call OpenRouter.

Checklist:
- [x] Add backend configuration loading for `OPENROUTER_API_KEY`.
- [x] Add a small OpenRouter client module.
- [x] Use `openai/gpt-oss-120b:free` as the configured model.
- [x] Add one backend endpoint or internal test path to validate AI connectivity.
- [x] Keep request and response handling minimal and observable.
- [x] Fail clearly if the API key is missing.

Tests:
- Automated backend test for request construction with mocked HTTP if needed.
- Manual connectivity test that asks the model `2+2`.

Success criteria:
- The backend can make a successful OpenRouter call with the configured model.
- The `2+2` connectivity check succeeds in a real local run.
- Missing configuration produces a clear error.

## Part 9: Structured AI Board Updates

Goal: send board context plus chat history to the model and receive structured results.

Checklist:
- [x] Define the structured output schema for AI responses.
- [x] Include the current board JSON in each AI request.
- [x] Include the user's question and recent conversation history.
- [x] Parse the structured output safely in the backend.
- [x] Support responses that either only answer the user or answer and update the board.
- [x] Validate any AI-proposed board update before returning it.
- [x] Keep the contract simple for the frontend.

Tests:
- Backend tests for prompt payload construction.
- Backend tests for structured output parsing.
- Backend tests for no-op AI responses and board-update AI responses.
- Backend tests for invalid AI output handling.

Success criteria:
- The backend returns a structured response containing assistant text.
- The backend can also return an optional updated board payload.
- Invalid model output does not corrupt stored board data.

## Part 10: AI Chat Sidebar

Goal: add the AI chat experience to the UI and reflect board updates automatically.

Checklist:
- [x] Design and build a sidebar chat UI that fits the existing visual system.
- [x] Add message input, message list, and loading states.
- [x] Send board context and chat history through the backend AI endpoint.
- [x] Render the assistant reply in the sidebar.
- [x] Apply AI-driven board updates to the UI automatically when returned.
- [x] Persist AI-updated board state through the existing backend flow.
- [x] Ensure the layout works on desktop and mobile widths.

Tests:
- Frontend unit tests for chat UI state changes where practical.
- Frontend integration or e2e tests for sending a message and rendering a response.
- Frontend integration or e2e tests for AI-driven board updates appearing automatically.
- Manual responsive check for the sidebar layout.

Success criteria:
- Users can chat with the AI from the board screen.
- AI replies render clearly in the sidebar.
- AI-generated board updates appear in the board without a manual refresh.
- The chat UI feels consistent with the current app styling and remains simple.
