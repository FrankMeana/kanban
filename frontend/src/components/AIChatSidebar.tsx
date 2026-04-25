"use client";

import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react";

export type AIChatSidebarMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  boardUpdated?: boolean;
};

type AIChatSidebarProps = {
  messages: AIChatSidebarMessage[];
  onSubmit: (message: string) => Promise<void> | void;
  isSending: boolean;
  errorMessage?: string;
};

export const AIChatSidebar = ({
  messages,
  onSubmit,
  isSending,
  errorMessage = "",
}: AIChatSidebarProps) => {
  const [draft, setDraft] = useState("");
  const formRef = useRef<HTMLFormElement | null>(null);
  const logEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const logEnd = logEndRef.current;
    if (logEnd && typeof logEnd.scrollIntoView === "function") {
      logEnd.scrollIntoView({ block: "end" });
    }
  }, [messages, isSending]);

  const submitDraft = async () => {
    const nextMessage = draft.trim();
    if (!nextMessage || isSending) {
      return;
    }

    setDraft("");
    await onSubmit(nextMessage);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await submitDraft();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (
      event.nativeEvent.isComposing ||
      event.shiftKey ||
      event.altKey ||
      event.ctrlKey ||
      event.metaKey
    ) {
      return;
    }

    if (event.key !== "Enter" && event.code !== "NumpadEnter") {
      return;
    }

    event.preventDefault();
    event.stopPropagation();
    formRef.current?.requestSubmit();
  };

  return (
    <aside
      className="rounded-[30px] border border-[var(--stroke)] bg-white/90 p-5 shadow-[var(--shadow)] backdrop-blur xl:sticky xl:top-8"
      data-testid="ai-sidebar"
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.28em] text-[var(--gray-text)]">
            Sidebar AI
          </p>
          <h2 className="mt-3 font-display text-2xl font-semibold text-[var(--navy-dark)]">
            AI Assistant
          </h2>
        </div>
        <div className="rounded-full border border-[rgba(32,157,215,0.18)] bg-[rgba(32,157,215,0.08)] px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--primary-blue)]">
          Create, edit, move
        </div>
      </div>

      <p className="mt-3 text-sm leading-6 text-[var(--gray-text)]">
        Ask for card changes in plain language. Column renaming stays manual for now.
      </p>

      <div
        className="mt-5 flex max-h-[420px] min-h-[320px] flex-col gap-3 overflow-y-auto rounded-[24px] border border-[var(--stroke)] bg-[var(--surface)] p-4"
        role="log"
        aria-label="AI conversation"
      >
        {messages.length === 0 ? (
          <div className="flex flex-1 items-center justify-center rounded-[20px] border border-dashed border-[var(--stroke)] px-5 py-8 text-center text-sm leading-6 text-[var(--gray-text)]">
            Try “Create a card for stakeholder interviews in Backlog” or “Move card-1 to Done.”
          </div>
        ) : (
          <>
            {messages.map((message) => (
              <article
                key={message.id}
                className={`max-w-[92%] rounded-[22px] px-4 py-3 shadow-[0_12px_24px_rgba(3,33,71,0.06)] ${
                  message.role === "user"
                    ? "ml-auto bg-[var(--secondary-purple)] text-white"
                    : "mr-auto border border-[var(--stroke)] bg-white text-[var(--navy-dark)]"
                }`}
              >
                <p className="text-[11px] font-semibold uppercase tracking-[0.2em] opacity-80">
                  {message.role === "user" ? "You" : "AI"}
                </p>
                <p className="mt-2 text-sm leading-6">{message.content}</p>
                {message.boardUpdated ? (
                  <p className="mt-3 text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--primary-blue)]">
                    Board updated
                  </p>
                ) : null}
              </article>
            ))}
            {isSending ? (
              <article
                className="mr-auto max-w-[92%] rounded-[22px] border border-[var(--stroke)] bg-white px-4 py-3 text-[var(--navy-dark)] shadow-[0_12px_24px_rgba(3,33,71,0.06)]"
                role="status"
                aria-label="AI is responding"
              >
                <p className="text-[11px] font-semibold uppercase tracking-[0.2em] opacity-80">
                  AI
                </p>
                <div className="mt-3 flex items-center gap-2" aria-hidden="true">
                  <span className="h-2.5 w-2.5 rounded-full bg-[var(--primary-blue)] animate-[bounce_1s_infinite]" />
                  <span
                    className="h-2.5 w-2.5 rounded-full bg-[var(--primary-blue)] animate-[bounce_1s_infinite]"
                    style={{ animationDelay: "0.15s" }}
                  />
                  <span
                    className="h-2.5 w-2.5 rounded-full bg-[var(--primary-blue)] animate-[bounce_1s_infinite]"
                    style={{ animationDelay: "0.3s" }}
                  />
                </div>
                <p className="mt-3 text-xs font-semibold uppercase tracking-[0.18em] text-[var(--gray-text)]">
                  Thinking...
                </p>
              </article>
            ) : null}
          </>
        )}
        <div ref={logEndRef} aria-hidden="true" />
      </div>

      {errorMessage ? (
        <div
          className="mt-4 rounded-2xl border border-[rgba(117,57,145,0.18)] bg-[rgba(117,57,145,0.08)] px-4 py-3 text-sm text-[var(--navy-dark)]"
          role="alert"
        >
          {errorMessage}
        </div>
      ) : null}

      <form
        ref={formRef}
        className="mt-4 space-y-3"
        onSubmit={(event) => void handleSubmit(event)}
      >
        <label className="block">
          <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
            Ask AI
          </span>
          <textarea
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            rows={4}
            placeholder="Ask AI to create, edit, or move cards..."
            aria-label="Ask AI"
            className="mt-2 w-full resize-none rounded-[22px] border border-[var(--stroke)] bg-white px-4 py-3 text-sm leading-6 text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
            disabled={isSending}
            onKeyDownCapture={handleKeyDown}
          />
        </label>

        <button
          type="submit"
          disabled={isSending || !draft.trim()}
          className="w-full rounded-full bg-[var(--secondary-purple)] px-5 py-3 text-sm font-semibold uppercase tracking-[0.18em] text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSending ? "Sending..." : "Send"}
        </button>
      </form>
    </aside>
  );
};
