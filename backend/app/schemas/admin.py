"""Admin uçları için istek ve yanıt şemaları."""

import uuid
from datetime import date as dt_date
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.schemas.sets import SourceOut


class AdminCardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    text: str
    category: str
    is_lie: bool
    true_text: str | None
    mutation_type: str | None
    why_plausible: str | None
    source_quote: str
    source: SourceOut


class AdminSetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    lang: str
    number: int
    publish_date: dt_date
    status: str
    lie_position: int
    difficulty: float | None
    approved_at: datetime | None
    generation_run_id: uuid.UUID | None
    correction_note: str | None
    cards: list[AdminCardOut]


class AdminSetList(BaseModel):
    items: list[AdminSetOut]
    total: int


class AdminCardPatch(BaseModel):
    position: int = Field(ge=1, le=5)
    text: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=60, max_length=220)]
        | None
    ) = None
    true_text: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
        | None
    ) = None
    category: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)] | None
    ) = None


class AdminSetPatch(BaseModel):
    action: Literal["approve", "reject"] | None = None
    cards: list[AdminCardPatch] | None = None

    @field_validator("cards")
    @classmethod
    def validate_unique_positions(
        cls, value: list[AdminCardPatch] | None
    ) -> list[AdminCardPatch] | None:
        if value is None:
            return None
        positions = [c.position for c in value]
        if len(positions) != len(set(positions)):
            raise ValueError("Aynı kart pozisyonu birden fazla kez gönderilemez")
        return value


class ReportOut(BaseModel):
    id: uuid.UUID
    status: str
    reason: str
    created_at: datetime
    set_date: dt_date
    set_lang: str
    set_number: int
    card_position: int
    card_text: str
    is_lie: bool


class ReportPatch(BaseModel):
    status: Literal["accepted", "dismissed"]
    correction_note: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
        | None
    ) = None


class GenerateRequest(BaseModel):
    days: int = Field(default=7, ge=1, le=14)
    lang: Literal["tr", "en"] = "tr"


class GenerateOut(BaseModel):
    run_id: uuid.UUID


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    started_at: datetime
    finished_at: datetime | None
    status: str
    trigger: str
    lang: str
    sets_created: int
    tokens_in: int
    tokens_out: int


class RunDetailOut(RunOut):
    log: list[dict[str, Any]]


class OverviewOut(BaseModel):
    approved_ahead: int
    drafts: int
    open_reports: int
    last_run: RunOut | None
