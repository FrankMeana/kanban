from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_sample_api_endpoint() -> None:
    with TestClient(app) as client:
        response = client.get("/api/message")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello from FastAPI.",
        "detail": "The backend is reachable from the static page.",
    }


def test_root_serves_html() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_session_is_unauthenticated_by_default() -> None:
    with TestClient(app) as client:
        response = client.get("/api/auth/session")

    assert response.status_code == 200
    assert response.json() == {"authenticated": False}


def test_login_sets_session_cookie() -> None:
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


def test_invalid_login_does_not_authenticate_user() -> None:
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


def test_logout_clears_session() -> None:
    with TestClient(app) as client:
        client.post("/api/auth/login", json={"username": "user", "password": "password"})
        logout_response = client.post("/api/auth/logout")
        session_response = client.get("/api/auth/session")

    assert logout_response.status_code == 200
    assert logout_response.json() == {"authenticated": False}
    assert session_response.status_code == 200
    assert session_response.json() == {"authenticated": False}
