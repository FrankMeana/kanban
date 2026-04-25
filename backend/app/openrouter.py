import os

import httpx
from pydantic import BaseModel, ValidationError


DEFAULT_OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_OPENROUTER_MODEL = "openai/gpt-oss-120b:free"
DEFAULT_OPENROUTER_APP_NAME = "Project Management MVP"
DEFAULT_OPENROUTER_APP_URL = "http://localhost:8000"


class OpenRouterConfigError(RuntimeError):
    pass


class OpenRouterRequestError(RuntimeError):
    pass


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


def ask_openrouter(message: str, username: str) -> OpenRouterResponse:
    request_body = {
        "model": get_openrouter_model(),
        "messages": [{"role": "user", "content": message}],
        "user": username,
    }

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
            f"OpenRouter request failed with status {exc.response.status_code}: {detail}"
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
