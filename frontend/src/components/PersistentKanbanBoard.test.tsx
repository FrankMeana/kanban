import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { PersistentKanbanBoard } from "@/components/PersistentKanbanBoard";
import { initialData } from "@/lib/kanban";

const mockFetch = vi.fn();

const jsonResponse = (body: unknown, status = 200) =>
  Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    })
  );

describe("PersistentKanbanBoard", () => {
  beforeEach(() => {
    mockFetch.mockReset();
    vi.stubGlobal("fetch", mockFetch);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("loads the board from the backend", async () => {
    mockFetch.mockImplementation(() => jsonResponse(initialData));

    render(
      <PersistentKanbanBoard
        signedInUser="user"
        onLogout={() => undefined}
        onSessionExpired={() => undefined}
      />
    );

    expect(await screen.findByRole("heading", { name: /kanban studio/i })).toBeVisible();
    expect(screen.getAllByTestId(/column-/i)).toHaveLength(5);
  });

  it("persists board updates after a column rename", async () => {
    mockFetch.mockImplementation((input, init) => {
      if (typeof input === "string" && input.endsWith("/api/board") && init?.method === "PUT") {
        return jsonResponse(JSON.parse(String(init.body)));
      }
      return jsonResponse(initialData);
    });

    render(
      <PersistentKanbanBoard
        signedInUser="user"
        onLogout={() => undefined}
        onSessionExpired={() => undefined}
      />
    );

    const column = (await screen.findAllByTestId(/column-/i))[0];
    const input = within(column).getByLabelText("Column title");
    fireEvent.change(input, { target: { value: "Research" } });

    await waitFor(() => {
      expect(
        mockFetch.mock.calls.some(
          ([url, init]) =>
            url === "/api/board" &&
            init?.method === "PUT" &&
            String(init.body).includes("Research")
        )
      ).toBe(true);
    });
  });
});
