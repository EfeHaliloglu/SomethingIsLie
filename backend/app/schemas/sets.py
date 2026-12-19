"""Set, gönderim, arşiv, hata bildirimi ve /me/stats şemaları."""

import uuid
from datetime import UTC, datetime
from datetime import date as dt_date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_serializer,
    field_validator,
)


class UnrevealedCardOut(BaseModel):
    """Açılmamış set kartı: cevap anahtarı alanları yapısal olarak burada yoktur."""

    model_config = ConfigDict(from_attributes=True)

    position: int
    text: str
    category: str


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lang: str
    title: str
    url: str
    oldid: int


class RevealedCardOut(BaseModel):
    """Açılmış set kartı. `why_plausible` yalnızca yalan kartında doludur."""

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


class SubmissionCreate(BaseModel):
    confidences: list[int]
    dwell_ms: list[int] | None = None

    @field_validator("confidences")
    @classmethod
    def validate_confidences(cls, value: list[int]) -> list[int]:
        if len(value) != 5:
            raise ValueError("confidences tam 5 eleman içermelidir")
        if any(c < 0 or c > 100 for c in value):
            raise ValueError("Her güven değeri 0 ile 100 arasında olmalıdır")
        if sum(value) != 100:
            raise ValueError("Güven değerlerinin toplamı 100 olmalıdır")
        return value

    @field_validator("dwell_ms")
    @classmethod
    def validate_dwell_ms(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        if len(value) != 5:
            raise ValueError("dwell_ms tam 5 eleman içermelidir")
        if any(d < 0 or d > 3_600_000 for d in value):
            raise ValueError("Her dwell_ms değeri 0 ile 3600000 arasında olmalıdır")
        return value


class SubmissionOut(BaseModel):
    """Açılmamış sette ve mühür yanıtında dönen gönderim: score alanı yoktur."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    confidences: list[int]
    dwell_ms: list[int] | None
    submitted_at: datetime


class RevealedSubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    confidences: list[int]
    dwell_ms: list[int] | None
    submitted_at: datetime
    score: float | None


class SetStatsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    players: int
    fooled_rate: float | None
    avg_score: float | None
    avg_confidences: list[float]
    most_suspected_truth_position: int | None
    avg_dwell_ms: list[float] | None


class UnrevealedSetOut(BaseModel):
    lang: str
    number: int
    date: dt_date
    revealed: Literal[False] = False
    reveal_at: datetime
    cards: list[UnrevealedCardOut]
    submission: SubmissionOut | None

    @field_serializer("reveal_at", when_used="json")
    def _serialize_reveal_at(self, value: datetime) -> str:
        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


class RevealedSetOut(BaseModel):
    lang: str
    number: int
    date: dt_date
    revealed: Literal[True] = True
    lie_position: int
    cards: list[RevealedCardOut]
    correction_note: str | None
    stats: SetStatsOut | None
    submission: RevealedSubmissionOut | None


class ArchiveSetItem(BaseModel):
    number: int
    date: dt_date
    revealed: bool
    played: bool
    score: float | None


class ArchiveSetList(BaseModel):
    items: list[ArchiveSetItem]
    total: int


class CardReportCreate(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CardReportOut(BaseModel):
    id: uuid.UUID
    status: str


class HistoryItem(BaseModel):
    lang: str
    date: dt_date
    number: int
    score: float


class MeStatsOut(BaseModel):
    games_scored: int = 0
    avg_score: float | None = None
    best_score: float | None = None
    lies_caught: int = 0
    calibration: dict[str, list[int]] = Field(default_factory=dict)
    mutations: dict[str, list[int]] = Field(default_factory=dict)
    current_streak: int = 0
    best_streak: int = 0
    calibration_error: float | None = None
    calibration_grade: str | None = None
    history: list[HistoryItem] = Field(default_factory=list)
