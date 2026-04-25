import sqlite3
from pathlib import Path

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
            json={"username": "user", "password": "password"},
        )
        session_response = client.get("/api/auth/session")

    assert login_response.status_code == 200
    assert login_response.json() == {"authenticated": True, "username": "user"}
    assert session_response.status_code == 200
    assert session_response.json() == {"authenticated": True, "username": "user"}


def test_invalid_login_does_not_authenticate_user(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        login_response = client.post(
            "/api/auth/login",
            json={"username": "user", "password": "wrong"},
        )
        session_response = client.get("/api/auth/session")

    assert login_response.status_code == 401
    assert login_response.json() == {"detail": "Invalid username or password."}
    assert session_response.status_code == 200
    assert session_response.json() == {"authenticated": False}


def test_logout_clears_session(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "pm.sqlite3"))
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "user", "password": "password"})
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
        client.post("/api/auth/login", json={"username": "user", "password": "password"})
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
        client.post("/api/auth/login", json={"username": "user", "password": "password"})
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
        client.post("/api/auth/login", json={"username": "user", "password": "password"})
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
        client.post("/api/auth/login", json={"username": "user", "password": "password"})
        response = client.put(
            "/api/board",
            json={"columns": [], "cards": {}, "unexpected": True},
        )

    assert response.status_code == 422
