import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AIChatSidebar } from "@/components/AIChatSidebar";

describe("AIChatSidebar", () => {
  it("submits on Enter from the textarea", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(
      <AIChatSidebar
        messages={[]}
        onSubmit={onSubmit}
        isSending={false}
      />
    );

    const textarea = screen.getByLabelText(/ask ai/i);
    await userEvent.type(textarea, "Move card-1 to Done.");
    fireEvent.keyDown(textarea, { key: "Enter", code: "Enter" });

    expect(onSubmit).toHaveBeenCalledWith("Move card-1 to Done.");
  });

  it("keeps Shift+Enter for multiline input", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    render(
      <AIChatSidebar
        messages={[]}
        onSubmit={onSubmit}
        isSending={false}
      />
    );

    const textarea = screen.getByLabelText(/ask ai/i);
    await userEvent.type(textarea, "Line one");
    fireEvent.keyDown(textarea, {
      key: "Enter",
      code: "Enter",
      shiftKey: true,
    });

    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("shows an animated pending indicator while the AI response is in flight", () => {
    render(
      <AIChatSidebar
        messages={[
          { id: "msg-1", role: "user", content: "What should I do next?" },
        ]}
        onSubmit={() => undefined}
        isSending
      />
    );

    expect(screen.getByRole("status", { name: /ai is responding/i })).toBeVisible();
    expect(screen.getByText(/thinking/i)).toBeVisible();
  });

  it("scrolls to the latest chat interaction", () => {
    const scrollIntoViewSpy = vi.spyOn(
      window.HTMLElement.prototype,
      "scrollIntoView"
    );

    const { rerender } = render(
      <AIChatSidebar
        messages={[
          { id: "msg-1", role: "user", content: "What should I do next?" },
        ]}
        onSubmit={() => undefined}
        isSending={false}
      />
    );

    rerender(
      <AIChatSidebar
        messages={[
          { id: "msg-1", role: "user", content: "What should I do next?" },
          {
            id: "msg-2",
            role: "assistant",
            content: "Focus on review first.",
          },
        ]}
        onSubmit={() => undefined}
        isSending={false}
      />
    );

    expect(scrollIntoViewSpy).toHaveBeenCalled();
  });
});
