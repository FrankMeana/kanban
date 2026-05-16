import { useState } from "react";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { KanbanBoard } from "@/components/KanbanBoard";
import { initialData, type BoardData } from "@/lib/kanban";

const getFirstColumn = () => screen.getAllByTestId(/column-/i)[0];

const ControlledKanbanBoard = ({ initial = initialData }: { initial?: BoardData }) => {
  const [board, setBoard] = useState<BoardData>(initial);
  return <KanbanBoard board={board} onBoardChange={setBoard} />;
};

describe("KanbanBoard", () => {
  beforeEach(() => {
    vi.spyOn(window, "confirm").mockReturnValue(true);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders five columns", () => {
    render(<ControlledKanbanBoard />);
    expect(screen.getAllByTestId(/column-/i)).toHaveLength(5);
  });

  it("renames a column", async () => {
    render(<ControlledKanbanBoard />);
    const column = getFirstColumn();
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    expect(input).toHaveValue("New Name");
  });

  it("renames a card title", async () => {
    render(<ControlledKanbanBoard />);
    const card = screen.getByTestId("card-card-1");
    await userEvent.click(within(card).getByRole("button", { name: "Align roadmap themes" }));
    const input = within(card).getByLabelText("Card title");

    await userEvent.clear(input);
    await userEvent.type(input, "Roadmap alignment");

    expect(input).toHaveValue("Roadmap alignment");
  });

  it("renames card details after clicking them", async () => {
    render(<ControlledKanbanBoard />);
    const card = screen.getByTestId("card-card-1");
    await userEvent.click(
      within(card).getByRole("button", {
        name: /draft quarterly themes with impact statements and metrics/i,
      })
    );
    const input = within(card).getByLabelText("Card details");

    await userEvent.clear(input);
    await userEvent.type(input, "Updated details");

    expect(input).toHaveValue("Updated details");
  });

  it("adds and removes a card", async () => {
    render(<ControlledKanbanBoard />);
    const column = getFirstColumn();
    const addButton = within(column).getByRole("button", {
      name: /add a card/i,
    });
    await userEvent.click(addButton);

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    await userEvent.type(titleInput, "New card");
    const detailsInput = within(column).getByPlaceholderText(/details/i);
    await userEvent.type(detailsInput, "Notes");

    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    expect(
      within(column).getByRole("button", { name: "New card" })
    ).toBeInTheDocument();

    const deleteButton = within(column).getByRole("button", {
      name: /delete new card/i,
    });
    await userEvent.click(deleteButton);

    expect(window.confirm).toHaveBeenCalledWith(
      expect.stringContaining("New card")
    );
    expect(
      within(column).queryByRole("button", { name: "New card" })
    ).not.toBeInTheDocument();
  });

  it("does not delete a card when confirmation is declined", async () => {
    vi.spyOn(window, "confirm").mockReturnValue(false);
    render(<ControlledKanbanBoard />);
    const card = screen.getByTestId("card-card-1");
    const deleteButton = within(card).getByRole("button", {
      name: /delete align roadmap themes/i,
    });

    await userEvent.click(deleteButton);

    expect(card).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Align roadmap themes" })
    ).toBeInTheDocument();
  });

  it("shows a large empty drop zone when a column has no cards", async () => {
    render(<ControlledKanbanBoard />);
    const reviewColumn = screen.getByTestId("column-col-review");
    const deleteButton = within(reviewColumn).getByRole("button", {
      name: /delete qa micro-interactions/i,
    });

    await userEvent.click(deleteButton);

    expect(
      within(reviewColumn).getByText(/drop a card anywhere in this column/i)
    ).toBeInTheDocument();
  });
});
