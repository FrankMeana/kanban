import type { APIRequestContext, Page } from "@playwright/test";
import { expect, test } from "@playwright/test";
import { initialData } from "../src/lib/kanban";

const resetBoard = async (request: APIRequestContext) => {
  await request.post("/api/auth/login", {
    data: { username: "Frank", password: "Harbor!Slate47Mint" },
  });
  await request.put("/api/board", {
    data: initialData,
  });
  await request.post("/api/auth/logout");
};

const login = async (page: Page, password = "Harbor!Slate47Mint") => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Access your board" })).toBeVisible();
  await page.getByLabel("Username").fill("Frank");
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: /sign in/i }).click();
};

test("requires login before showing the kanban board", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Access your board" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).not.toBeVisible();
});

test("rejects invalid credentials", async ({ page }) => {
  await login(page, "wrong");
  await expect(page.getByText("Invalid username or password.")).toBeVisible();
});

test("loads the persisted board after login and keeps the session on refresh", async ({
  page,
  request,
}) => {
  await resetBoard(request);
  await login(page);
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
  await expect(page.getByText("All changes saved")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
  await expect(
    page.locator('[data-testid^="column-"]').first().getByLabel("Column title")
  ).toHaveValue("Backlog");
});

test("persists a renamed column across refresh and re-login", async ({
  page,
  request,
}) => {
  await resetBoard(request);
  await login(page);

  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByLabel("Column title").fill("Research");
  await expect(page.getByText("All changes saved")).toBeVisible();

  await page.reload();
  await expect(
    page.locator('[data-testid^="column-"]').first().getByLabel("Column title")
  ).toHaveValue("Research");

  await page.getByRole("button", { name: /log out/i }).click();
  await login(page);
  await expect(
    page.locator('[data-testid^="column-"]').first().getByLabel("Column title")
  ).toHaveValue("Research");
});

test("persists a renamed card title across refresh", async ({ page, request }) => {
  await resetBoard(request);
  await login(page);

  const firstCard = page.getByTestId("card-card-1");
  await firstCard.getByRole("button", { name: "Align roadmap themes", exact: true }).click();
  await firstCard.getByLabel("Card title").fill("Roadmap alignment");
  await firstCard.getByLabel("Card title").blur();
  await expect(page.getByText("All changes saved")).toBeVisible();

  await page.reload();
  await expect(
    page
      .getByTestId("card-card-1")
      .getByRole("button", { name: "Roadmap alignment", exact: true })
  ).toBeVisible();
});

test("persists renamed card details across refresh", async ({ page, request }) => {
  await resetBoard(request);
  await login(page);

  const firstCard = page.getByTestId("card-card-1");
  await firstCard
    .getByRole("button", {
      name: /draft quarterly themes with impact statements and metrics/i,
    })
    .click();
  await firstCard.getByLabel("Card details").fill("Updated detail copy.");
  await firstCard.getByLabel("Card details").blur();
  await expect(page.getByText("All changes saved")).toBeVisible();

  await page.reload();
  await expect(
    page.getByTestId("card-card-1").getByRole("button", { name: "Updated detail copy." })
  ).toBeVisible();
});

test("persists a new card after refresh", async ({ page, request }) => {
  await resetBoard(request);
  await login(page);

  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Persisted card");
  await firstColumn.getByPlaceholder("Details").fill("Saved through the API.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(page.getByText("All changes saved")).toBeVisible();

  await page.reload();
  await expect(
    firstColumn.getByRole("button", { name: "Persisted card", exact: true })
  ).toBeVisible();
});

test("persists a moved card after refresh", async ({ page, request }) => {
  await resetBoard(request);
  await login(page);

  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  await page.mouse.move(cardBox.x + 8, cardBox.y + 8);
  await page.mouse.down();
  await page.mouse.move(
    columnBox.x + columnBox.width / 2,
    columnBox.y + 120,
    { steps: 12 }
  );
  await page.mouse.up();
  await expect(page.getByTestId("column-col-review").getByTestId("card-card-1")).toBeVisible();
  await expect(page.getByText("All changes saved")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("column-col-review").getByTestId("card-card-1")).toBeVisible();
});

test("renders an AI reply in the sidebar", async ({ page, request }) => {
  await resetBoard(request);

  await page.route("**/api/ai/chat", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        reply: "You should finish the review column first.",
        board: null,
        model: "openai/gpt-oss-120b:free",
        usage: null,
      }),
    });
  });

  await login(page);
  await page.getByLabel("Ask AI").fill("What should I do next?");
  await page.getByRole("button", { name: /^send$/i }).click();

  await expect(page.getByText("What should I do next?")).toBeVisible();
  await expect(page.getByText("You should finish the review column first.")).toBeVisible();
});

test("applies an AI board update and keeps it after refresh", async ({ page, request }) => {
  await resetBoard(request);

  await page.route("**/api/ai/chat", async (route) => {
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        reply: "Moved card-1 to Done.",
        board: {
          ...initialData,
          columns: initialData.columns.map((column) =>
            column.id === "col-backlog"
              ? {
                  ...column,
                  cardIds: column.cardIds.filter((id) => id !== "card-1"),
                }
              : column.id === "col-done"
                ? { ...column, cardIds: [...column.cardIds, "card-1"] }
                : column
          ),
        },
        model: "openai/gpt-oss-120b:free",
        usage: null,
      }),
    });
  });

  await login(page);
  await page.getByLabel("Ask AI").fill("Move card-1 to Done.");
  await page.getByRole("button", { name: /^send$/i }).click();

  await expect(page.getByText("Moved card-1 to Done.")).toBeVisible();
  await expect(page.getByText("Board updated")).toBeVisible();
  await expect(page.getByTestId("column-col-done").getByTestId("card-card-1")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("column-col-done").getByTestId("card-card-1")).toBeVisible();
});

test("logs out and returns to the login screen", async ({ page, request }) => {
  await resetBoard(request);
  await login(page);
  await page.getByRole("button", { name: /log out/i }).click();
  await expect(page.getByRole("heading", { name: "Access your board" })).toBeVisible();
});
