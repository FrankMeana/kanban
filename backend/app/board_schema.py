from pydantic import BaseModel, ConfigDict, Field, model_validator


class CardPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=100)
    title: str = Field(max_length=200)
    details: str = Field(max_length=2000)


class ColumnPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=100)
    title: str = Field(max_length=100)
    cardIds: list[str]


class BoardPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    columns: list[ColumnPayload] = Field(min_length=1)
    cards: dict[str, CardPayload]

    @model_validator(mode="after")
    def validate_board_relationships(self) -> "BoardPayload":
        column_ids = [column.id for column in self.columns]
        if len(column_ids) != len(set(column_ids)):
            raise ValueError("Column ids must be unique.")

        if set(self.cards) != {card.id for card in self.cards.values()}:
            raise ValueError("Each card key must match the nested card id.")

        referenced_card_ids: list[str] = []
        for column in self.columns:
            if len(column.cardIds) != len(set(column.cardIds)):
                raise ValueError(f"Column '{column.id}' contains duplicate card ids.")
            referenced_card_ids.extend(column.cardIds)

        unknown_card_ids = sorted(set(referenced_card_ids) - set(self.cards))
        if unknown_card_ids:
            raise ValueError(
                f"Columns reference unknown card ids: {', '.join(unknown_card_ids)}."
            )

        if len(referenced_card_ids) != len(set(referenced_card_ids)):
            raise ValueError("Each card must appear in only one column.")

        unassigned_card_ids = sorted(set(self.cards) - set(referenced_card_ids))
        if unassigned_card_ids:
            raise ValueError(
                f"Cards must appear in a column. Missing: {', '.join(unassigned_card_ids)}."
            )

        return self
