from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.board_schema import BoardPayload, CardPayload, ColumnPayload


class AIBoardDraftColumn(BaseModel):
    """Relaxed column for AI response parsing. Same fields as ColumnPayload
    but with no length constraints, since enforce_column_structure rebases
    onto the original board's column metadata anyway."""

    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    cardIds: list[str] = Field(default_factory=list)


class AIBoardDraft(BaseModel):
    """Relaxed board for AI response parsing. Skips the integrity checks of
    BoardPayload because enforce_column_structure will produce a strict
    BoardPayload from this draft."""

    model_config = ConfigDict(extra="forbid")

    columns: list[AIBoardDraftColumn] = Field(default_factory=list)
    cards: dict[str, CardPayload] = Field(default_factory=dict)


class AIConversationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Conversation message content cannot be blank.")
        return trimmed


class AIChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4000)
    history: list[AIConversationMessage] = Field(default_factory=list, max_length=50)
    board: BoardPayload | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Message cannot be blank.")
        return trimmed


class AIUsageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class AIChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str
    board: BoardPayload | None = None
    model: str
    usage: AIUsageResponse | None = None


class AIModelOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str = Field(min_length=1)
    board: AIBoardDraft | None = None

    @field_validator("reply")
    @classmethod
    def validate_reply(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Reply cannot be blank.")
        return trimmed


class AIModelOutputCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str | None = None
    board: AIBoardDraft | None = None

    @field_validator("reply")
    @classmethod
    def normalize_reply(cls, value: str | None) -> str | None:
        if value is None:
            return None
        trimmed = value.strip()
        return trimmed or None

    @model_validator(mode="after")
    def validate_candidate(self) -> "AIModelOutputCandidate":
        if self.reply is None and self.board is None:
            raise ValueError("At least one of reply or board must be present.")
        return self
