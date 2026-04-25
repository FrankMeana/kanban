"use client";

import { useEffect, useState, type FormEvent } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";

type SessionPayload = {
  authenticated: boolean;
  username?: string;
};

const initialFormState = {
  username: "user",
  password: "password",
};

const authRequest = async (
  input: RequestInfo | URL,
  init?: RequestInit
): Promise<SessionPayload> => {
  const response = await fetch(input, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });

  const payload = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      payload && typeof payload.detail === "string"
        ? payload.detail
        : "Authentication request failed.";
    throw new Error(message);
  }

  return payload as SessionPayload;
};

export const AuthApp = () => {
  const [status, setStatus] = useState<"loading" | "authenticated" | "unauthenticated">(
    "loading"
  );
  const [sessionUser, setSessionUser] = useState("");
  const [formState, setFormState] = useState(initialFormState);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let isCancelled = false;

    const loadSession = async () => {
      try {
        const payload = await authRequest("/api/auth/session", { method: "GET" });
        if (isCancelled) {
          return;
        }

        if (payload.authenticated && payload.username) {
          setSessionUser(payload.username);
          setStatus("authenticated");
          return;
        }

        setStatus("unauthenticated");
      } catch {
        if (!isCancelled) {
          setStatus("unauthenticated");
          setError("Unable to check your session right now.");
        }
      }
    };

    loadSession();

    return () => {
      isCancelled = true;
    };
  }, []);

  const handleLogin = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setIsSubmitting(true);
    setError("");

    try {
      const payload = await authRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify(formState),
      });
      setSessionUser(payload.username ?? "");
      setStatus("authenticated");
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to sign in right now."
      );
      setStatus("unauthenticated");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleLogout = async () => {
    setIsSubmitting(true);
    setError("");

    try {
      await authRequest("/api/auth/logout", {
        method: "POST",
      });
      setSessionUser("");
      setFormState(initialFormState);
      setStatus("unauthenticated");
    } catch {
      setError("Unable to log out right now.");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (status === "loading") {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[var(--surface)] px-6">
        <div className="rounded-[28px] border border-[var(--stroke)] bg-white px-8 py-10 text-center shadow-[var(--shadow)]">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-[var(--gray-text)]">
            Session Check
          </p>
          <h1 className="mt-3 font-display text-3xl font-semibold text-[var(--navy-dark)]">
            Loading workspace
          </h1>
          <p className="mt-3 text-sm text-[var(--gray-text)]">
            Confirming your local sign-in state.
          </p>
        </div>
      </main>
    );
  }

  if (status === "authenticated") {
    return (
      <KanbanBoard
        signedInUser={sessionUser}
        onLogout={handleLogout}
        isLoggingOut={isSubmitting}
      />
    );
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[var(--surface)] px-6 py-10">
      <div className="pointer-events-none absolute left-0 top-0 h-[360px] w-[360px] -translate-x-1/3 -translate-y-1/3 rounded-full bg-[radial-gradient(circle,_rgba(32,157,215,0.25)_0%,_rgba(32,157,215,0.05)_55%,_transparent_70%)]" />
      <div className="pointer-events-none absolute bottom-0 right-0 h-[420px] w-[420px] translate-x-1/4 translate-y-1/4 rounded-full bg-[radial-gradient(circle,_rgba(117,57,145,0.18)_0%,_rgba(117,57,145,0.05)_55%,_transparent_75%)]" />

      <section className="relative w-full max-w-md rounded-[32px] border border-[var(--stroke)] bg-white/90 p-8 shadow-[var(--shadow)] backdrop-blur">
        <p className="text-xs font-semibold uppercase tracking-[0.32em] text-[var(--gray-text)]">
          Local Sign In
        </p>
        <h1 className="mt-3 font-display text-4xl font-semibold text-[var(--navy-dark)]">
          Access your board
        </h1>
        <p className="mt-3 text-sm leading-6 text-[var(--gray-text)]">
          Use the MVP credentials to enter the workspace. This flow is intentionally
          simple for local development.
        </p>

        <form className="mt-8 space-y-4" onSubmit={handleLogin}>
          <label className="block">
            <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
              Username
            </span>
            <input
              value={formState.username}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, username: event.target.value }))
              }
              className="mt-2 w-full rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-4 py-3 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
              autoComplete="username"
              aria-label="Username"
            />
          </label>

          <label className="block">
            <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--gray-text)]">
              Password
            </span>
            <input
              type="password"
              value={formState.password}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, password: event.target.value }))
              }
              className="mt-2 w-full rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-4 py-3 text-sm text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
              autoComplete="current-password"
              aria-label="Password"
            />
          </label>

          {error ? (
            <div
              className="rounded-2xl border border-[rgba(117,57,145,0.18)] bg-[rgba(117,57,145,0.08)] px-4 py-3 text-sm text-[var(--navy-dark)]"
              role="alert"
            >
              {error}
            </div>
          ) : null}

          <button
            type="submit"
            className="w-full rounded-full bg-[var(--secondary-purple)] px-5 py-3 text-sm font-semibold uppercase tracking-[0.18em] text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-70"
            disabled={isSubmitting}
          >
            {isSubmitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="mt-6 rounded-2xl border border-[var(--stroke)] bg-[var(--surface)] px-4 py-4 text-sm text-[var(--gray-text)]">
          <p className="font-semibold text-[var(--navy-dark)]">MVP credentials</p>
          <p className="mt-2">
            Username: <span className="font-medium text-[var(--primary-blue)]">user</span>
          </p>
          <p>
            Password: <span className="font-medium text-[var(--primary-blue)]">password</span>
          </p>
        </div>
      </section>
    </main>
  );
};
