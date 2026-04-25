import type { APIRequestContext, Page } from "@playwright/test";
import { expect, test } from "@playwright/test";
import { initialData } from "../src/lib/kanban";

const resetBoard = async (request: APIRequestContext) => {
  await request.post("/api/auth/login", {
    data: { username: "user", password: "password" },
  });
  await request.put("/api/board", {
    data: initialData,
  });
  await request.post("/api/auth/logout");
};

const login = async (page: Page, password = "password") => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Access your board" })).toBeVisible();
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
  await expect(firstColumn.getByText("Persisted card")).toBeVisible();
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

  await page.mouse.move(
    cardBox.x + cardBox.width / 2,
    cardBox.y + cardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    columnBox.x + columnBox.width / 2,
    columnBox.y + 120,
    { steps: 12 }
  );
  await page.mouse.up();
  await expect(page.getByText("All changes saved")).toBeVisible();

  await page.reload();
  await expect(page.getByTestId("column-col-review").getByTestId("card-card-1")).toBeVisible();
});

test("logs out and returns to the login screen", async ({ page, request }) => {
  await resetBoard(request);
  await login(page);
  await page.getByRole("button", { name: /log out/i }).click();
  await expect(page.getByRole("heading", { name: "Access your board" })).toBeVisible();
});
