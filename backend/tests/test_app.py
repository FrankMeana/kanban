import json
import sqlite3
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_sample_api_endpoint(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        response = client.get("/api/message")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello from FastAPI.",
        "detail": "The backend is reachable from the static page.",
    }


def test_root_serves_html(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_session_is_unauthenticated_by_default(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        response = client.get("/api/auth/session")

    assert response.status_code == 200
    assert response.json() == {"authenticated": False}


def test_login_sets_session_cookie(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        login_response = client.post(
            "/api/auth/login",
            json={"username": "Frank", "password": "Harbor!Slate47Mint"},
        )
        session_response = client.get("/api/auth/session")

    assert login_response.status_code == 200
    assert login_response.json() == {"authenticated": True, "username": "Frank"}
    assert session_response.status_code == 200
    assert session_response.json() == {"authenticated": True, "username": "Frank"}


def test_invalid_login_does_not_authenticate_user(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        login_response = client.post(
            "/api/auth/login",
            json={"username": "Frank", "password": "wrong"},
        )
        session_response = client.get("/api/auth/session")

    assert login_response.status_code == 401
    assert login_response.json() == {"detail": "Invalid username or password."}
    assert session_response.status_code == 200
    assert session_response.json() == {"authenticated": False}


def test_logout_clears_session(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        logout_response = client.post("/api/auth/logout")
        session_response = client.get("/api/auth/session")

    assert logout_response.status_code == 200
    assert logout_response.json() == {"authenticated": False}
    assert session_response.status_code == 200
    assert session_response.json() == {"authenticated": False}


def test_board_requires_authentication(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        response = client.get("/api/board")

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required."}


def test_board_is_seeded_for_authenticated_user(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "pm.sqlite3"
    monkeypatch.setenv("DB_PATH", str(db_path))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.get("/api/board")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["columns"]) == 5
    assert payload["cards"]["card-1"]["title"] == "Align roadmap themes"
    assert db_path.exists()


def test_board_request_creates_database_and_tables(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "nested" / "pm.sqlite3"
    monkeypatch.setenv("DB_PATH", str(db_path))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        client.get("/api/board")

    assert db_path.exists()
    with sqlite3.connect(db_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
    assert {"users", "boards"}.issubset(tables)


def test_put_board_persists_updates(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "pm.sqlite3"
    monkeypatch.setenv("DB_PATH", str(db_path))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        board = client.get("/api/board").json()
        board["columns"][0]["title"] = "Ideas"
        board["cards"]["card-1"]["title"] = "Updated title"

        put_response = client.put("/api/board", json=board)
        get_response = client.get("/api/board")

    assert put_response.status_code == 200
    assert put_response.json()["columns"][0]["title"] == "Ideas"
    assert get_response.status_code == 200
    assert get_response.json()["columns"][0]["title"] == "Ideas"
    assert get_response.json()["cards"]["card-1"]["title"] == "Updated title"

    with sqlite3.connect(db_path) as connection:
        row = connection.execute("SELECT board_json FROM boards").fetchone()
    assert row is not None
    assert "Updated title" in row[0]


def test_put_board_rejects_invalid_payload(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.put(
            "/api/board",
            json={"columns": [], "cards": {}, "unexpected": True},
        )

    assert response.status_code == 422


def test_put_board_rejects_unknown_card_reference(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        board = client.get("/api/board").json()
        board["columns"][0]["cardIds"].append("card-missing")
        response = client.put("/api/board", json=board)

    assert response.status_code == 422


def test_put_board_rejects_oversized_card_title(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        board = client.get("/api/board").json()
        board["cards"]["card-1"]["title"] = "x" * 201
        response = client.put("/api/board", json=board)

    assert response.status_code == 422


def test_ai_chat_rejects_oversized_message(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post(
            "/api/ai/chat",
            json={"message": "x" * 4001},
        )

    assert response.status_code == 422


def test_ai_chat_requires_authentication(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))

    with TestClient(app) as client:
        response = client.post("/api/ai/chat", json={"message": "What is 2+2?"})

    assert response.status_code == 401
    assert response.json() == {"detail": "Authentication required."}


def test_ai_chat_includes_board_history_and_structured_output_request(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    captured: dict[str, object] = {}
    original_post = httpx.Client.post

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        captured["url"] = url
        captured["headers"] = kwargs.get("headers")
        captured["json"] = kwargs.get("json")
        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '{"reply":"No changes needed.","board":null}',
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 2,
                    "total_tokens": 12,
                },
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        board = client.get("/api/board").json()
        response = client.post(
            "/api/ai/chat",
            json={
                "message": "What should I work on next?",
                "history": [
                    {"role": "user", "content": "Help me review this board."},
                    {"role": "assistant", "content": "Sure, what would you like to do?"},
                ],
                "board": board,
            },
        )

    assert response.status_code == 200
    assert response.json() == {
        "reply": "No changes needed.",
        "board": None,
        "model": "openai/gpt-oss-120b:free",
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 2,
            "total_tokens": 12,
        },
    }
    assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert captured["headers"] == {
        "Authorization": "Bearer test-api-key",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-OpenRouter-Title": "Project Management MVP",
    }
    request_json = captured["json"]
    assert isinstance(request_json, dict)
    assert request_json["model"] == "openai/gpt-oss-120b:free"
    assert request_json["user"] == "Frank"
    assert request_json["provider"] == {"require_parameters": True}
    assert request_json["temperature"] == 0
    assert request_json["response_format"]["type"] == "json_schema"
    assert request_json["response_format"]["json_schema"]["name"] == "kanban_ai_response"
    assert request_json["response_format"]["json_schema"]["strict"] is True
    messages = request_json["messages"]
    assert messages[0]["role"] == "system"
    assert "rename, add, remove, or reorder columns" in messages[0]["content"]
    assert messages[1] == {"role": "user", "content": "Help me review this board."}
    assert messages[2] == {
        "role": "assistant",
        "content": "Sure, what would you like to do?",
    }
    assert "Current board JSON:" in messages[3]["content"]
    assert "Align roadmap themes" in messages[3]["content"]
    assert "What should I work on next?" in messages[3]["content"]
    assert "Do not wrap it in markdown or code fences." in messages[3]["content"]


def test_ai_chat_retries_without_strict_schema_when_provider_cannot_handle_it(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    original_post = httpx.Client.post
    requests: list[dict[str, object]] = []

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        requests.append(kwargs.get("json"))
        request = httpx.Request("POST", url)

        if len(requests) == 1:
            return httpx.Response(
                404,
                request=request,
                json={
                    "error": {
                        "message": (
                            "No endpoints found that can handle the requested "
                            "parameters."
                        ),
                        "code": 404,
                    }
                },
            )

        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '```json\n{"reply":"No changes needed.","board":null}\n```',
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post("/api/ai/chat", json={"message": "Do I need to change anything?"})

    assert response.status_code == 200
    assert response.json()["reply"] == "No changes needed."
    assert len(requests) == 2
    assert requests[0]["provider"] == {"require_parameters": True}
    assert "response_format" in requests[0]
    assert "provider" not in requests[1]
    assert "response_format" not in requests[1]
    assert requests[1]["temperature"] == 0


def test_ai_chat_returns_board_update(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    original_post = httpx.Client.post

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        updated_board = {
            "columns": [
                {"id": "col-backlog", "title": "Backlog", "cardIds": ["card-2"]},
                {"id": "col-discovery", "title": "Discovery", "cardIds": ["card-3"]},
                {
                    "id": "col-progress",
                    "title": "In Progress",
                    "cardIds": ["card-4", "card-5"],
                },
                {"id": "col-review", "title": "Review", "cardIds": ["card-6"]},
                {"id": "col-done", "title": "Done", "cardIds": ["card-7", "card-8", "card-1"]},
            ],
            "cards": {
                "card-1": {
                    "id": "card-1",
                    "title": "Align roadmap themes",
                    "details": "Draft quarterly themes with impact statements and metrics.",
                },
                "card-2": {
                    "id": "card-2",
                    "title": "Gather customer signals",
                    "details": "Review support tags, sales notes, and churn feedback.",
                },
                "card-3": {
                    "id": "card-3",
                    "title": "Prototype analytics view",
                    "details": "Sketch initial dashboard layout and key drill-downs.",
                },
                "card-4": {
                    "id": "card-4",
                    "title": "Refine status language",
                    "details": "Standardize column labels and tone across the board.",
                },
                "card-5": {
                    "id": "card-5",
                    "title": "Design card layout",
                    "details": "Add hierarchy and spacing for scanning dense lists.",
                },
                "card-6": {
                    "id": "card-6",
                    "title": "QA micro-interactions",
                    "details": "Verify hover, focus, and loading states.",
                },
                "card-7": {
                    "id": "card-7",
                    "title": "Ship marketing page",
                    "details": "Final copy approved and asset pack delivered.",
                },
                "card-8": {
                    "id": "card-8",
                    "title": "Close onboarding sprint",
                    "details": "Document release notes and share internally.",
                },
            },
        }

        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(
                                {
                                    "reply": "Moved Align roadmap themes to Done.",
                                    "board": updated_board,
                                }
                            ),
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post(
            "/api/ai/chat",
            json={"message": "Move card-1 to Done."},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["reply"] == "Moved Align roadmap themes to Done."
    assert payload["board"] is not None
    assert payload["board"]["columns"][4]["cardIds"][-1] == "card-1"


def test_ai_chat_repairs_missing_reply_when_board_update_is_present(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    original_post = httpx.Client.post

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        updated_board = {
            "columns": [
                {"id": "col-backlog", "title": "Backlog", "cardIds": ["card-2"]},
                {"id": "col-discovery", "title": "Discovery", "cardIds": ["card-3"]},
                {
                    "id": "col-progress",
                    "title": "In Progress",
                    "cardIds": ["card-4", "card-5"],
                },
                {"id": "col-review", "title": "Review", "cardIds": ["card-6"]},
                {"id": "col-done", "title": "Done", "cardIds": ["card-7", "card-8", "card-1"]},
            ],
            "cards": {
                "card-1": {
                    "id": "card-1",
                    "title": "Align roadmap themes",
                    "details": "Draft quarterly themes with impact statements and metrics.",
                },
                "card-2": {
                    "id": "card-2",
                    "title": "Gather customer signals",
                    "details": "Review support tags, sales notes, and churn feedback.",
                },
                "card-3": {
                    "id": "card-3",
                    "title": "Prototype analytics view",
                    "details": "Sketch initial dashboard layout and key drill-downs.",
                },
                "card-4": {
                    "id": "card-4",
                    "title": "Refine status language",
                    "details": "Standardize column labels and tone across the board.",
                },
                "card-5": {
                    "id": "card-5",
                    "title": "Design card layout",
                    "details": "Add hierarchy and spacing for scanning dense lists.",
                },
                "card-6": {
                    "id": "card-6",
                    "title": "QA micro-interactions",
                    "details": "Verify hover, focus, and loading states.",
                },
                "card-7": {
                    "id": "card-7",
                    "title": "Ship marketing page",
                    "details": "Final copy approved and asset pack delivered.",
                },
                "card-8": {
                    "id": "card-8",
                    "title": "Close onboarding sprint",
                    "details": "Document release notes and share internally.",
                },
            },
        }

        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": json.dumps({"board": updated_board}),
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post("/api/ai/chat", json={"message": "Move card-1 to Done."})

    assert response.status_code == 200
    payload = response.json()
    assert payload["reply"] == "Updated the board."
    assert payload["board"] is not None
    assert payload["board"]["columns"][4]["cardIds"][-1] == "card-1"


def test_ai_chat_sanitizes_orphan_card_references_from_ai(
    tmp_path: Path, monkeypatch
) -> None:
    """
    When the AI returns a board referencing a card id that has no card data,
    enforce_column_structure silently drops the orphan reference instead of
    failing the request. Combined with the column structure being rebuilt
    from the original, this keeps the app usable even on malformed AI output.
    """
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    original_post = httpx.Client.post

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(
                                {
                                    "reply": "Done.",
                                    "board": {
                                        "columns": [
                                            {
                                                "id": "col-backlog",
                                                "title": "Backlog",
                                                "cardIds": ["card-missing"],
                                            }
                                        ],
                                        "cards": {},
                                    },
                                }
                            ),
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        original_board = client.get("/api/board").json()
        response = client.post("/api/ai/chat", json={"message": "Do something."})

    assert response.status_code == 200
    returned_board = response.json()["board"]
    assert [c["id"] for c in returned_board["columns"]] == [
        c["id"] for c in original_board["columns"]
    ]
    assert all("card-missing" not in c["cardIds"] for c in returned_board["columns"])
    assert "card-missing" not in returned_board["cards"]


def test_ai_chat_returns_clear_error_when_api_key_is_missing(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post("/api/ai/chat", json={"message": "What is 2+2?"})

    assert response.status_code == 500
    assert response.json() == {"detail": "OPENROUTER_API_KEY is not configured."}


def test_ai_chat_retries_on_transient_5xx_error(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")
    monkeypatch.setattr("app.openrouter.TRANSIENT_BACKOFF_SECONDS", 0)

    original_post = httpx.Client.post
    call_count = {"n": 0}

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        call_count["n"] += 1
        request = httpx.Request("POST", url)

        if call_count["n"] == 1:
            return httpx.Response(503, request=request, text="Service Unavailable")

        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '{"reply":"All good.","board":null}',
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post("/api/ai/chat", json={"message": "Status?"})

    assert response.status_code == 200
    assert response.json()["reply"] == "All good."
    assert call_count["n"] == 2


def test_ai_chat_clears_all_cards_but_preserves_columns(
    tmp_path: Path, monkeypatch
) -> None:
    """
    Reproduces the user-reported bug: asking the AI to 'delete all rows' caused
    it to return `columns: []` which wiped the board structure. The server-side
    enforce_column_structure guard must rebuild the columns from the original
    board so the app remains usable.
    """
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    original_post = httpx.Client.post

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(
                                {
                                    "reply": "Cleared all cards.",
                                    "board": {"columns": [], "cards": {}},
                                }
                            ),
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        original_board = client.get("/api/board").json()
        response = client.post("/api/ai/chat", json={"message": "Delete all rows."})

    assert response.status_code == 200
    payload = response.json()
    assert payload["reply"] == "Cleared all cards."
    assert payload["board"] is not None

    returned_board = payload["board"]
    assert [c["id"] for c in returned_board["columns"]] == [
        c["id"] for c in original_board["columns"]
    ]
    assert [c["title"] for c in returned_board["columns"]] == [
        c["title"] for c in original_board["columns"]
    ]
    assert all(c["cardIds"] == [] for c in returned_board["columns"])
    assert returned_board["cards"] == {}


def test_ai_chat_preserves_column_titles_when_ai_tries_to_rename(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")

    original_post = httpx.Client.post

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            request=request,
            json={
                "model": "openai/gpt-oss-120b:free",
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(
                                {
                                    "reply": "Renamed for you.",
                                    "board": {
                                        "columns": [
                                            {"id": "col-backlog", "title": "HACKED", "cardIds": []},
                                            {"id": "col-discovery", "title": "HACKED", "cardIds": []},
                                            {"id": "col-progress", "title": "HACKED", "cardIds": []},
                                            {"id": "col-review", "title": "HACKED", "cardIds": []},
                                            {"id": "col-done", "title": "HACKED", "cardIds": []},
                                        ],
                                        "cards": {},
                                    },
                                }
                            ),
                        }
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        original_board = client.get("/api/board").json()
        response = client.post("/api/ai/chat", json={"message": "Rename all the columns."})

    assert response.status_code == 200
    returned_board = response.json()["board"]
    assert [c["title"] for c in returned_board["columns"]] == [
        c["title"] for c in original_board["columns"]
    ]
    assert "HACKED" not in {c["title"] for c in returned_board["columns"]}


def test_put_board_rejects_empty_columns_list(tmp_path: Path, monkeypatch) -> None:
    """Schema-level safety net: a board with zero columns is never acceptable."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.put("/api/board", json={"columns": [], "cards": {}})

    assert response.status_code == 422


def test_ai_chat_does_not_retry_on_non_transient_error(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-api-key")
    monkeypatch.setattr("app.openrouter.TRANSIENT_BACKOFF_SECONDS", 0)

    original_post = httpx.Client.post
    call_count = {"n": 0}

    def fake_post(self: httpx.Client, url: str, *args, **kwargs) -> httpx.Response:
        if url != "https://openrouter.ai/api/v1/chat/completions":
            return original_post(self, url, *args, **kwargs)

        call_count["n"] += 1
        request = httpx.Request("POST", url)
        return httpx.Response(401, request=request, text="Unauthorized")

    monkeypatch.setattr(httpx.Client, "post", fake_post)

    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "Frank", "password": "Harbor!Slate47Mint"})
        response = client.post("/api/ai/chat", json={"message": "Status?"})

    assert response.status_code == 502
    assert call_count["n"] == 1

