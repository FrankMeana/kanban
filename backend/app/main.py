import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

from app.board_schema import BoardPayload
from app.db import get_or_create_board, init_db, save_board

STATIC_DIR = os.getenv("STATIC_DIR", "static")
VALID_USERNAME = "user"
VALID_PASSWORD = "password"
SESSION_USER_KEY = "username"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Project Management MVP", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "dev-session-secret"),
    same_site="lax",
    https_only=False,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    username: str
    password: str


def get_session_payload(request: Request) -> dict[str, str | bool]:
    username = request.session.get(SESSION_USER_KEY)
    if not username:
        return {"authenticated": False}
    return {"authenticated": True, "username": username}


def require_authenticated_username(request: Request) -> str:
    username = request.session.get(SESSION_USER_KEY)
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return str(username)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/message")
def sample_message() -> dict[str, str]:
    return {
        "message": "Hello from FastAPI.",
        "detail": "The backend is reachable from the static page.",
    }


@app.get("/api/auth/session")
def get_session(request: Request) -> dict[str, str | bool]:
    return get_session_payload(request)


@app.post("/api/auth/login")
def login(payload: LoginRequest, request: Request) -> dict[str, str | bool]:
    if payload.username != VALID_USERNAME or payload.password != VALID_PASSWORD:
        request.session.clear()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    request.session[SESSION_USER_KEY] = VALID_USERNAME
    return get_session_payload(request)


@app.post("/api/auth/logout")
def logout(request: Request) -> dict[str, bool]:
    request.session.clear()
    return {"authenticated": False}


@app.get("/api/board", response_model=BoardPayload)
def get_board(request: Request) -> BoardPayload:
    username = require_authenticated_username(request)
    return get_or_create_board(username)


@app.put("/api/board", response_model=BoardPayload)
def put_board(board: BoardPayload, request: Request) -> BoardPayload:
    username = require_authenticated_username(request)
    return save_board(username, board)


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend")
