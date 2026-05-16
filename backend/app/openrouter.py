import json
import os
import time

import httpx
from pydantic import BaseModel, ValidationError

from app.ai_schema import (
    AIBoardDraft,
    AIConversationMessage,
    AIModelOutput,
    AIModelOutputCandidate,
)
from app.board_schema import BoardPayload, CardPayload, ColumnPayload


DEFAULT_OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_OPENROUTER_MODEL = "openai/gpt-oss-120b:free"
DEFAULT_OPENROUTER_APP_NAME = "Project Management MVP"
DEFAULT_OPENROUTER_APP_URL = "http://localhost:8000"
AI_RESPONSE_SCHEMA_NAME = "kanban_ai_response"
TRANSIENT_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
MAX_TRANSIENT_RETRIES = 2
TRANSIENT_BACKOFF_SECONDS = 0.25
AI_SYSTEM_PROMPT = """
You are the AI assistant for a simple project management Kanban board.

You MAY:
- answer the user's question without changing the board
- create new cards (with a new unique id) inside an existing column
- edit a card's title or details
- move a card to another column, or reorder cards within a column
- delete one or more cards

You MUST NOT:
- rename, add, remove, or reorder columns
- change any column id
- change any card's id

When the board should not change, return null for the "board" field.

When the board should change, return the full updated board object.
The returned board MUST contain the exact same columns as the input: same column
ids, same titles, in the same order. Only the cardIds arrays inside each column
and the cards object may change. If the user asks for something that would
require changing the column structure (renaming, adding, removing, reordering),
refuse politely in the reply and return null for "board".

Every card id must be unique and must appear in exactly one column's cardIds list.
If you create a new card, give it a new unique id that does not already exist.
If the user asks to delete cards, remove them from both the cards object and the
cardIds lists.

Keep the assistant reply concise and helpful.
""".strip()


class OpenRouterConfigError(RuntimeError):
    pass


class OpenRouterRequestError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


class OpenRouterChoiceMessage(BaseModel):
    role: str
    content: str


class OpenRouterChoice(BaseModel):
    message: OpenRouterChoiceMessage


class OpenRouterUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class OpenRouterResponse(BaseModel):
    model: str
    choices: list[OpenRouterChoice]
    usage: OpenRouterUsage | None = None


class AISanitizedOutput(BaseModel):
    """Final AI response after enforce_column_structure has rebased the board
    onto the original column structure. board is a strict BoardPayload here."""

    reply: str
    board: BoardPayload | None = None


class OpenRouterAIResult(BaseModel):
    model: str
    output: AISanitizedOutput
    usage: OpenRouterUsage | None = None


def get_openrouter_api_key() -> str:
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        raise OpenRouterConfigError("OPENROUTER_API_KEY is not configured.")
    return api_key


def get_openrouter_model() -> str:
    return os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)


def get_openrouter_api_url() -> str:
    return os.getenv("OPENROUTER_API_URL", DEFAULT_OPENROUTER_API_URL)


def build_openrouter_headers(api_key: str) -> dict[str, str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    app_url = os.getenv("OPENROUTER_APP_URL", DEFAULT_OPENROUTER_APP_URL).strip()
    app_name = os.getenv("OPENROUTER_APP_NAME", DEFAULT_OPENROUTER_APP_NAME).strip()

    if app_url:
        headers["HTTP-Referer"] = app_url
    if app_name:
        headers["X-OpenRouter-Title"] = app_name

    return headers


def build_ai_user_message(board: BoardPayload, message: str) -> str:
    board_json = json.dumps(board.model_dump(mode="json"), indent=2)
    return (
        "Current board JSON:\n"
        f"{board_json}\n\n"
        "User request:\n"
        f"{message}\n\n"
        'Return JSON only that matches the required schema. The top-level object must '
        'always contain both "reply" and "board". Do not wrap it in markdown or code '
        'fences. Set "board" to null if the board should stay unchanged. If the board '
        "should change, return the full updated board."
    )


def build_ai_messages(
    board: BoardPayload, message: str, history: list[AIConversationMessage]
) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": AI_SYSTEM_PROMPT}]
    messages.extend(
        {"role": history_message.role, "content": history_message.content}
        for history_message in history
    )
    messages.append({"role": "user", "content": build_ai_user_message(board, message)})
    return messages


def build_ai_response_format() -> dict[str, object]:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": AI_RESPONSE_SCHEMA_NAME,
            "strict": True,
            "schema": AIModelOutput.model_json_schema(),
        },
    }


def _do_send_openrouter_request(request_body: dict[str, object]) -> OpenRouterResponse:
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                get_openrouter_api_url(),
                headers=build_openrouter_headers(get_openrouter_api_key()),
                json=request_body,
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        response_text = exc.response.text.strip()
        detail = response_text or exc.response.reason_phrase
        raise OpenRouterRequestError(
            f"OpenRouter request failed with status {exc.response.status_code}: {detail}",
            status_code=exc.response.status_code,
        ) from exc
    except httpx.HTTPError as exc:
        raise OpenRouterRequestError(f"OpenRouter request failed: {exc}") from exc

    try:
        completion = OpenRouterResponse.model_validate(response.json())
    except (ValueError, ValidationError) as exc:
        raise OpenRouterRequestError(
            "OpenRouter returned an unexpected response payload."
        ) from exc

    if not completion.choices:
        raise OpenRouterRequestError("OpenRouter returned no completion choices.")

    if not completion.choices[0].message.content.strip():
        raise OpenRouterRequestError("OpenRouter returned an empty assistant message.")

    return completion


def is_transient_error(exc: OpenRouterRequestError) -> bool:
    return exc.status_code is not None and exc.status_code in TRANSIENT_STATUS_CODES


def send_openrouter_request(request_body: dict[str, object]) -> OpenRouterResponse:
    request_body = {
        **request_body,
        "model": request_body.get("model", get_openrouter_model()),
    }

    last_exception: OpenRouterRequestError | None = None
    for attempt in range(MAX_TRANSIENT_RETRIES + 1):
        try:
            return _do_send_openrouter_request(request_body)
        except OpenRouterRequestError as exc:
            last_exception = exc
            if not is_transient_error(exc) or attempt >= MAX_TRANSIENT_RETRIES:
                raise
            time.sleep(TRANSIENT_BACKOFF_SECONDS * (2 ** attempt))

    assert last_exception is not None
    raise last_exception


def should_retry_without_strict_schema(exc: OpenRouterRequestError) -> bool:
    return exc.status_code == 404 and "requested parameters" in str(exc)


def extract_json_content(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 3:
            stripped = "\n".join(lines[1:-1]).strip()
    return stripped


def parse_ai_output(content: str) -> AIModelOutput:
    raw_payload: object
    try:
        raw_payload = json.loads(extract_json_content(content))
        return AIModelOutput.model_validate(raw_payload)
    except (ValueError, ValidationError) as exc:
        try:
            candidate = AIModelOutputCandidate.model_validate(raw_payload)
        except (UnboundLocalError, ValueError, ValidationError) as candidate_exc:
            raise OpenRouterRequestError(
                "OpenRouter returned an unexpected structured response payload."
            ) from candidate_exc

        fallback_reply = (
            candidate.reply
            if candidate.reply is not None
            else "Updated the board."
            if candidate.board is not None
            else "No board changes needed."
        )
        return AIModelOutput(reply=fallback_reply, board=candidate.board)


def enforce_column_structure(
    ai_board: AIBoardDraft, original: BoardPayload
) -> BoardPayload:
    """
    Force the AI's board onto the original column structure: same column ids,
    titles, and order. The AI may only redistribute cards across existing
    columns and add/edit/remove cards. Any column the AI tried to add, remove,
    rename, or reorder is silently reverted. Any card the AI placed in a
    non-existent column, or referenced without supplying card data, is dropped.
    Card data is rebuilt with id == key to keep BoardPayload's validator happy.
    """
    valid_column_ids = {col.id for col in original.columns}
    valid_card_ids = set(ai_board.cards.keys())

    placed: set[str] = set()
    cardids_by_column: dict[str, list[str]] = {}
    for col in ai_board.columns:
        if col.id not in valid_column_ids:
            continue
        unique: list[str] = []
        for card_id in col.cardIds:
            if card_id in valid_card_ids and card_id not in placed:
                unique.append(card_id)
                placed.add(card_id)
        cardids_by_column[col.id] = unique

    new_columns = [
        ColumnPayload(
            id=col.id,
            title=col.title,
            cardIds=cardids_by_column.get(col.id, []),
        )
        for col in original.columns
    ]

    filtered_cards = {
        cid: CardPayload(
            id=cid,
            title=ai_board.cards[cid].title,
            details=ai_board.cards[cid].details,
        )
        for cid in placed
    }

    return BoardPayload(columns=new_columns, cards=filtered_cards)


def ask_openrouter_for_board_help(
    message: str,
    username: str,
    board: BoardPayload,
    history: list[AIConversationMessage],
) -> OpenRouterAIResult:
    try:
        completion = send_openrouter_request(
            {
                "messages": build_ai_messages(
                    board=board, message=message, history=history
                ),
                "response_format": build_ai_response_format(),
                "provider": {"require_parameters": True},
                "temperature": 0,
                "user": username,
            }
        )
    except OpenRouterRequestError as exc:
        if not should_retry_without_strict_schema(exc):
            raise

        completion = send_openrouter_request(
            {
                "messages": build_ai_messages(
                    board=board, message=message, history=history
                ),
                "temperature": 0,
                "user": username,
            }
        )

    parsed = parse_ai_output(completion.choices[0].message.content)
    sanitized_board = (
        enforce_column_structure(parsed.board, original=board)
        if parsed.board is not None
        else None
    )

    return OpenRouterAIResult(
        model=completion.model,
        output=AISanitizedOutput(reply=parsed.reply, board=sanitized_board),
        usage=completion.usage,
    )
