import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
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
        signedInUser="Frank"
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
        signedInUser="Frank"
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

  it("persists board updates after a card title rename", async () => {
    mockFetch.mockImplementation((input, init) => {
      if (typeof input === "string" && input.endsWith("/api/board") && init?.method === "PUT") {
        return jsonResponse(JSON.parse(String(init.body)));
      }
      return jsonResponse(initialData);
    });

    render(
      <PersistentKanbanBoard
        signedInUser="Frank"
        onLogout={() => undefined}
        onSessionExpired={() => undefined}
      />
    );

    const card = await screen.findByTestId("card-card-1");
    fireEvent.click(within(card).getByRole("button", { name: "Align roadmap themes" }));
    const input = within(card).getByLabelText("Card title");
    fireEvent.change(input, { target: { value: "Roadmap alignment" } });

    await waitFor(() => {
      expect(
        mockFetch.mock.calls.some(
          ([url, init]) =>
            url === "/api/board" &&
            init?.method === "PUT" &&
            String(init.body).includes("Roadmap alignment")
        )
      ).toBe(true);
    });
  });

  it("renders the AI reply and persists an AI-updated board", async () => {
    mockFetch.mockImplementation((input, init) => {
      if (typeof input !== "string") {
        return jsonResponse(initialData);
      }

      if (input.endsWith("/api/ai/chat") && init?.method === "POST") {
        const payload = JSON.parse(String(init.body));
        expect(payload.message).toBe("Move card-1 to Done.");
        expect(payload.board.columns).toHaveLength(5);

        return jsonResponse({
          reply: "Moved card-1 to Done.",
          board: {
            ...initialData,
            columns: initialData.columns.map((column) =>
              column.id === "col-backlog"
                ? { ...column, cardIds: column.cardIds.filter((id) => id !== "card-1") }
                : column.id === "col-done"
                  ? { ...column, cardIds: [...column.cardIds, "card-1"] }
                  : column
            ),
          },
          model: "openai/gpt-oss-120b:free",
          usage: null,
        });
      }

      if (input.endsWith("/api/board") && init?.method === "PUT") {
        return jsonResponse(JSON.parse(String(init.body)));
      }

      return jsonResponse(initialData);
    });

    render(
      <PersistentKanbanBoard
        signedInUser="Frank"
        onLogout={() => undefined}
        onSessionExpired={() => undefined}
      />
    );

    await screen.findByRole("heading", { name: /kanban studio/i });
    await userEvent.type(screen.getByLabelText(/ask ai/i), "Move card-1 to Done.");
    await userEvent.click(screen.getByRole("button", { name: /^send$/i }));

    expect(await screen.findByText("Moved card-1 to Done.")).toBeVisible();
    expect(await screen.findByText(/board updated/i)).toBeVisible();

    await waitFor(() => {
      expect(
        within(screen.getByTestId("column-col-done")).getByRole("button", {
          name: "Align roadmap themes",
        })
      ).toBeInTheDocument();
    });

    await waitFor(() => {
      expect(
        mockFetch.mock.calls.some(
          ([url, init]) =>
            url === "/api/board" &&
            init?.method === "PUT" &&
            String(init.body).includes('"col-done"') &&
            String(init.body).includes('"card-1"')
        )
      ).toBe(true);
    });
  });
});
