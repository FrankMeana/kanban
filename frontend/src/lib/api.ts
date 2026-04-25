import type { BoardData } from "@/lib/kanban";

export type SessionPayload = {
  authenticated: boolean;
  username?: string;
};

export type AIChatHistoryMessage = {
  role: "user" | "assistant";
  content: string;
};

export type AIChatResponse = {
  reply: string;
  board: BoardData | null;
  model: string;
  usage?: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  } | null;
};

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const jsonRequest = async <T>(
  input: RequestInfo | URL,
  init?: RequestInit
): Promise<T> => {
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(input, {
    ...init,
    headers,
    cache: "no-store",
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      payload && typeof payload.detail === "string"
        ? payload.detail
        : "Request failed.";
    throw new ApiError(message, response.status);
  }

  return payload as T;
};

export const getSession = () =>
  jsonRequest<SessionPayload>("/api/auth/session", { method: "GET" });

export const login = (username: string, password: string) =>
  jsonRequest<SessionPayload>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });

export const logout = () =>
  jsonRequest<{ authenticated: boolean }>("/api/auth/logout", {
    method: "POST",
  });

export const getBoard = () =>
  jsonRequest<BoardData>("/api/board", { method: "GET" });

export const putBoard = (board: BoardData) =>
  jsonRequest<BoardData>("/api/board", {
    method: "PUT",
    body: JSON.stringify(board),
  });

export const chatWithAI = ({
  message,
  history,
  board,
}: {
  message: string;
  history: AIChatHistoryMessage[];
  board: BoardData;
}) =>
  jsonRequest<AIChatResponse>("/api/ai/chat", {
    method: "POST",
    body: JSON.stringify({ message, history, board }),
  });
