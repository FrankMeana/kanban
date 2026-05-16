"use client";

import { useEffect, useRef, useState } from "react";
import {
  AIChatSidebar,
  type AIChatSidebarMessage,
} from "@/components/AIChatSidebar";
import { KanbanBoard } from "@/components/KanbanBoard";
import { ApiError, chatWithAI, getBoard, putBoard } from "@/lib/api";
import { createId, type BoardData } from "@/lib/kanban";

type PersistentKanbanBoardProps = {
  signedInUser: string;
  onLogout: () => void;
  isLoggingOut?: boolean;
  onSessionExpired: () => void;
};

export const PersistentKanbanBoard = ({
  signedInUser,
  onLogout,
  isLoggingOut = false,
  onSessionExpired,
}: PersistentKanbanBoardProps) => {
  const [board, setBoard] = useState<BoardData | null>(null);
  const [loadError, setLoadError] = useState("");
  const [saveError, setSaveError] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [chatMessages, setChatMessages] = useState<AIChatSidebarMessage[]>([]);
  const [chatError, setChatError] = useState("");
  const [isSendingChat, setIsSendingChat] = useState(false);
  const isMountedRef = useRef(true);
  const saveQueueRef = useRef(Promise.resolve());
  const pendingSaveCountRef = useRef(0);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const loadPersistedBoard = async () => {
    setIsLoading(true);
    setLoadError("");

    try {
      const nextBoard = await getBoard();
      if (!isMountedRef.current) {
        return;
      }
      setBoard(nextBoard);
    } catch (error) {
      if (!isMountedRef.current) {
        return;
      }

      if (error instanceof ApiError && error.status === 401) {
        onSessionExpired();
        return;
      }

      setLoadError("Unable to load your board right now.");
    } finally {
      if (isMountedRef.current) {
        setIsLoading(false);
      }
    }
  };

  useEffect(() => {
    void loadPersistedBoard();
  }, []);

  const queueSave = (nextBoard: BoardData) => {
    pendingSaveCountRef.current += 1;
    setIsSaving(true);
    setSaveError("");

    const runSave = async () => {
      try {
        await putBoard(nextBoard);
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          onSessionExpired();
          return;
        }

        if (isMountedRef.current) {
          setSaveError("Unable to save your latest board changes.");
        }
      } finally {
        pendingSaveCountRef.current -= 1;
        if (isMountedRef.current && pendingSaveCountRef.current === 0) {
          setIsSaving(false);
        }
      }
    };

    saveQueueRef.current = saveQueueRef.current.then(runSave, runSave);
  };

  const handleBoardChange = (nextBoard: BoardData) => {
    setBoard(nextBoard);
    queueSave(nextBoard);
  };

  const handleSendChatMessage = async (message: string) => {
    if (!board || isSendingChat) {
      return;
    }

    setIsSendingChat(true);
    setChatError("");
    setChatMessages((prev) => [
      ...prev,
      {
        id: createId("msg"),
        role: "user",
        content: message,
      },
    ]);

    try {
      const response = await chatWithAI({
        message,
        history: chatMessages
          .slice(-10)
          .map(({ role, content }) => ({ role, content })),
        board,
      });

      if (!isMountedRef.current) {
        return;
      }

      setChatMessages((prev) => [
        ...prev,
        {
          id: createId("msg"),
          role: "assistant",
          content: response.reply,
          boardUpdated: response.board !== null,
        },
      ]);

      if (response.board) {
        setBoard(response.board);
        queueSave(response.board);
      }
    } catch (error) {
      if (!isMountedRef.current) {
        return;
      }

      if (error instanceof ApiError && error.status === 401) {
        onSessionExpired();
        return;
      }

      setChatError(
        error instanceof Error
          ? error.message
          : "Unable to reach the AI assistant right now."
      );
    } finally {
      if (isMountedRef.current) {
        setIsSendingChat(false);
      }
    }
  };

  if (isLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[var(--surface)] px-6">
        <div className="rounded-[28px] border border-[var(--stroke)] bg-white px-8 py-10 text-center shadow-[var(--shadow)]">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
            Board Sync
          </p>
          <h1 className="mt-3 font-display text-3xl font-semibold text-[var(--navy-dark)]">
            Loading board
          </h1>
          <p className="mt-3 text-sm text-[var(--gray-text)]">
            Fetching your board from the server.
          </p>
        </div>
      </main>
    );
  }

  if (!board) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[var(--surface)] px-6">
        <div className="max-w-md rounded-[28px] border border-[var(--stroke)] bg-white px-8 py-10 text-center shadow-[var(--shadow)]">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
            Board Sync
          </p>
          <h1 className="mt-3 font-display text-3xl font-semibold text-[var(--navy-dark)]">
            Board unavailable
          </h1>
          <p className="mt-3 text-sm text-[var(--gray-text)]">
            {loadError || "Unable to load your board right now."}
          </p>
          <button
            type="button"
            onClick={() => void loadPersistedBoard()}
            className="mt-6 rounded-full bg-[var(--secondary-purple)] px-5 py-3 text-sm font-semibold uppercase tracking-[0.18em] text-white transition hover:brightness-110"
          >
            Retry
          </button>
        </div>
      </main>
    );
  }

  const boardStatusMessage = saveError
    ? saveError
    : isSaving
      ? "Saving changes..."
      : "All changes saved";

  return (
    <KanbanBoard
      board={board}
      onBoardChange={handleBoardChange}
      signedInUser={signedInUser}
      onLogout={onLogout}
      isLoggingOut={isLoggingOut}
      boardStatusMessage={boardStatusMessage}
      boardStatusTone={saveError ? "error" : "neutral"}
      sidebar={
        <AIChatSidebar
          messages={chatMessages}
          onSubmit={handleSendChatMessage}
          isSending={isSendingChat}
          errorMessage={chatError}
        />
      }
    />
  );
};
