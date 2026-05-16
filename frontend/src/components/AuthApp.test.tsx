import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AuthApp } from "@/components/AuthApp";
import { initialData } from "@/lib/kanban";

const mockFetch = vi.fn();

const jsonResponse = (body: unknown, status = 200) =>
  Promise.resolve(
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    })
  );

describe("AuthApp", () => {
  beforeEach(() => {
    mockFetch.mockReset();
    vi.stubGlobal("fetch", mockFetch);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("shows the login form when the session is unauthenticated", async () => {
    mockFetch.mockImplementation(() => jsonResponse({ authenticated: false }));

    render(<AuthApp />);

    expect(
      await screen.findByRole("heading", { name: /access your board/i })
    ).toBeVisible();
    expect(
      screen.queryByRole("heading", { name: /kanban studio/i })
    ).not.toBeInTheDocument();
  });

  it("logs in successfully and renders the board", async () => {
    mockFetch
      .mockImplementationOnce(() => jsonResponse({ authenticated: false }))
      .mockImplementationOnce(() =>
        jsonResponse({ authenticated: true, username: "Frank" })
      )
      .mockImplementationOnce(() => jsonResponse(initialData));

    render(<AuthApp />);

    await screen.findByRole("heading", { name: /access your board/i });
    await userEvent.type(screen.getByLabelText(/username/i), "Frank");
    await userEvent.type(screen.getByLabelText(/password/i), "Harbor!Slate47Mint");
    await userEvent.click(screen.getByRole("button", { name: /^sign in$/i }));

    expect(
      await screen.findByRole("heading", { name: /kanban studio/i })
    ).toBeVisible();
    expect(screen.getByText("Frank")).toBeVisible();
  });

  it("shows an error when login fails", async () => {
    mockFetch
      .mockImplementationOnce(() => jsonResponse({ authenticated: false }))
      .mockImplementationOnce(() =>
        jsonResponse({ detail: "Invalid username or password." }, 401)
      );

    render(<AuthApp />);

    await screen.findByRole("heading", { name: /access your board/i });
    await userEvent.type(screen.getByLabelText(/username/i), "Frank");
    await userEvent.type(screen.getByLabelText(/password/i), "wrong");
    await userEvent.click(screen.getByRole("button", { name: /^sign in$/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Invalid username or password."
    );
  });

  it("logs out and returns to the login form", async () => {
    mockFetch
      .mockImplementationOnce(() =>
        jsonResponse({ authenticated: true, username: "Frank" })
      )
      .mockImplementationOnce(() => jsonResponse(initialData))
      .mockImplementationOnce(() => jsonResponse({ authenticated: false }));

    render(<AuthApp />);

    expect(
      await screen.findByRole("heading", { name: /kanban studio/i })
    ).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: /log out/i }));

    await waitFor(() => {
      expect(
        screen.getByRole("heading", { name: /access your board/i })
      ).toBeVisible();
    });
  });
});
