import json
import os
import sqlite3
from pathlib import Path

from app.board_schema import BoardPayload
from app.default_board import build_default_board


CREATE_USERS_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_BOARDS_SQL = """
CREATE TABLE IF NOT EXISTS boards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    board_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
"""


def get_db_path() -> Path:
    return Path(os.getenv("DB_PATH", "data/pm.sqlite3"))


def get_connection() -> sqlite3.Connection:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    with get_connection() as connection:
        connection.execute(CREATE_USERS_SQL)
        connection.execute(CREATE_BOARDS_SQL)
        connection.commit()


def get_or_create_user_id(connection: sqlite3.Connection, username: str) -> int:
    connection.execute(
        "INSERT OR IGNORE INTO users (username) VALUES (?)",
        (username,),
    )
    row = connection.execute(
        "SELECT id FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    if row is None:
        raise RuntimeError("Unable to resolve user row after insert.")
    return int(row["id"])


def get_or_create_board(username: str) -> BoardPayload:
    init_db()
    with get_connection() as connection:
        user_id = get_or_create_user_id(connection, username)
        row = connection.execute(
            "SELECT board_json FROM boards WHERE user_id = ?",
            (user_id,),
        ).fetchone()

        if row:
            return BoardPayload.model_validate(json.loads(row["board_json"]))

        board = build_default_board()
        connection.execute(
            "INSERT INTO boards (user_id, board_json) VALUES (?, ?)",
            (user_id, json.dumps(board.model_dump(mode="json"))),
        )
        connection.commit()
        return board


def save_board(username: str, board: BoardPayload) -> BoardPayload:
    init_db()
    with get_connection() as connection:
        user_id = get_or_create_user_id(connection, username)
        board_json = json.dumps(board.model_dump(mode="json"))

        connection.execute(
            """
            INSERT INTO boards (user_id, board_json)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                board_json = excluded.board_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (user_id, board_json),
        )
        connection.commit()
        return board
