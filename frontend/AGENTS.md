# Frontend Guide

This directory contains the Next.js frontend for the project management MVP. It is statically exported for backend serving, but it can still be developed and tested locally from this folder.

## Stack

- Next.js App Router
- React 19
- TypeScript
- Tailwind CSS v4
- `@dnd-kit` for drag and drop
- Vitest + Testing Library for unit tests
- Playwright for end-to-end tests

## Current behavior

- The app renders a login screen at `/` until the user is authenticated.
- The accepted MVP credentials are `Frank` / `Harbor!Slate47Mint`.
- The frontend checks session state through backend auth endpoints.
- After login, the app renders a single Kanban board at `/`.
- The board has 5 columns: Backlog, Discovery, In Progress, Review, and Done.
- Column titles are editable inline.
- Cards can be added inside any column.
- Cards can be removed.
- Cards can be dragged within a column or between columns.
- Login state persists across refresh through a backend session cookie.
- Board state loads from the backend after login.
- Board changes are persisted back to the backend as whole-board saves.
- Board changes now survive refresh and re-login for the same user.
- The board screen includes an AI sidebar for chat-driven card updates.
- AI replies stay in client state for the current session only.
- AI-proposed board updates are applied immediately in the UI and then persisted through the existing whole-board save flow.

## Important files

- `src/app/layout.tsx`
  Loads global styles, Google fonts, and page metadata.
- `src/app/page.tsx`
  Renders the auth-aware app shell for the home page.
- `src/app/globals.css`
  Defines the color palette and base styling tokens used across the app.
- `src/components/AuthApp.tsx`
  Owns session check, login form, login/logout requests, and conditional rendering between the login screen and the board.
- `src/components/PersistentKanbanBoard.tsx`
  Loads the board from the backend, queues whole-board saves, and handles simple loading and failure states.
- `src/components/KanbanBoard.tsx`
  Main board component. Supports both uncontrolled demo usage and controlled persisted usage, owns the board interaction logic, and can render the optional sidebar layout.
- `src/components/AIChatSidebar.tsx`
  Presentational chat sidebar for the board screen.
- `src/components/KanbanColumn.tsx`
  Renders a column, inline title editing, sortable card list, and new-card form.
- `src/components/KanbanCard.tsx`
  Renders an individual draggable card and its remove action.
- `src/components/KanbanCardPreview.tsx`
  Renders the drag overlay preview.
- `src/components/NewCardForm.tsx`
  Handles add-card form open/close state and submission.
- `src/lib/kanban.ts`
  Defines the board types, demo seed data, `moveCard`, and `createId`.
- `src/lib/api.ts`
  Frontend API client for auth, board persistence, and AI chat requests.

## Data shape

The frontend board model is:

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

This shape should remain the source of truth for backend payload compatibility unless we intentionally migrate it later.

## Styling notes

- The color scheme already matches the project brief:
  - Accent yellow: `#ecad0a`
  - Blue primary: `#209dd7`
  - Purple secondary: `#753991`
  - Dark navy: `#032147`
  - Gray text: `#888888`
- The UI uses `Space Grotesk` for display text and `Manrope` for body text.
- The current design is intentionally polished and should be preserved as backend features are added.

## Tests

- `src/lib/kanban.test.ts`
  Covers the board utility logic.
- `src/components/AuthApp.test.tsx`
  Covers unauthenticated state, successful login, failed login, and logout state transitions.
- `src/components/PersistentKanbanBoard.test.tsx`
  Covers board loading, save-trigger behavior, and AI-driven board updates.
- `src/components/KanbanBoard.test.tsx`
  Covers rendering, column renaming, and add/remove card interactions.
- `tests/kanban.spec.ts`
  Covers login gating, failed login, persisted load, refresh persistence, logout, persisted board interactions, and route-mocked AI sidebar flows in Playwright.

Useful commands:

- `npm run test:unit`
- `npm run test:e2e`
- `npm run test:all`

## Guidance for future work here

- Keep the board interactions simple. Do not add extra product features unless required by the current plan step.
- Preserve the current visual language unless a planned feature requires extending it.
- Keep auth checks and board data flow separate. `AuthApp` owns authentication state, while `PersistentKanbanBoard` owns backend board loading and saving.
- Keep AI orchestration in `PersistentKanbanBoard`; keep `AIChatSidebar` presentational.
- Keep the board payload aligned with the backend whole-board API and avoid introducing per-card API assumptions unless a later plan step requires them.
- Keep tests close to behavior changes. Do not postpone test updates until later steps.
