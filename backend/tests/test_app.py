from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_sample_api_endpoint() -> None:
    response = client.get("/api/message")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello from FastAPI.",
        "detail": "The backend is reachable from the static page.",
    }


def test_root_serves_html() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Call sample API" in response.text
