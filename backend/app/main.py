from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


STATIC_DIR = "static"

app = FastAPI(title="Project Management MVP")


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/message")
def sample_message() -> dict[str, str]:
    return {
        "message": "Hello from FastAPI.",
        "detail": "The backend is reachable from the static page.",
    }


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
