"""Oyun tabloları: kaynak, set, kart, gönderim, istatistik, hata bildirimi."""

import uuid
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, CreatedAtMixin, IdMixin


class SetStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    PUBLISHED = "published"
    REVEALED = "revealed"
    REJECTED = "rejected"


PLAYABLE_STATUSES = (SetStatus.APPROVED.value, SetStatus.PUBLISHED.value, SetStatus.REVEALED.value)

# İçerik baskıları (kart dili). Her baskının kendi günlük seti ve dosya numarası vardır.
EDITIONS = ("tr", "en")
DEFAULT_EDITION = "tr"


class MutationType(StrEnum):
    NUMBER = "number"
    DATE = "date"
    PLACE = "place"
    PERSON = "person"
    SUPERLATIVE = "superlative"
    CAUSE = "cause"


class Source(IdMixin, Base):
    __tablename__ = "sources"
    __table_args__ = (UniqueConstraint("lang", "title", "oldid", name="lang_title_oldid"),)

    lang: Mapped[str] = mapped_column(String(8), nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    oldid: Mapped[int] = mapped_column(BigInteger, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class DailySet(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "daily_sets"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'approved', 'published', 'revealed', 'rejected')",
            name="status_valid",
        ),
        CheckConstraint("lie_position BETWEEN 1 AND 5", name="lie_position_range"),
        CheckConstraint("lang IN ('tr', 'en')", name="lang_valid"),
        # Reddedilen set tarihi ve numarayı bloke etmez; yerine yeni taslak üretilebilir.
        Index(
            "uq_daily_sets_lang_publish_date_active",
            "lang",
            "publish_date",
            unique=True,
            postgresql_where=text("status <> 'rejected'"),
        ),
        Index(
            "uq_daily_sets_lang_number_active",
            "lang",
            "number",
            unique=True,
            postgresql_where=text("status <> 'rejected'"),
        ),
    )

    lang: Mapped[str] = mapped_column(
        String(8), nullable=False, default=DEFAULT_EDITION, server_default=DEFAULT_EDITION
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    publish_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=SetStatus.DRAFT.value)
    lie_position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    difficulty: Mapped[float | None] = mapped_column(Float)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    correction_note: Mapped[str | None] = mapped_column(Text)
    generation_run_id: Mapped[uuid.UUID | None] = mapped_column()

    cards: Mapped[list["Card"]] = relationship(
        back_populates="daily_set",
        order_by="Card.position",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class Card(IdMixin, Base):
    __tablename__ = "cards"
    __table_args__ = (
        UniqueConstraint("set_id", "position", name="set_position"),
        CheckConstraint("position BETWEEN 1 AND 5", name="position_range"),
        CheckConstraint("(is_lie AND true_text IS NOT NULL) OR NOT is_lie", name="lie_has_truth"),
    )

    set_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("daily_sets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_lie: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    true_text: Mapped[str | None] = mapped_column(Text)
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="RESTRICT"), nullable=False
    )
    source_quote: Mapped[str] = mapped_column(Text, nullable=False)
    mutation_type: Mapped[str | None] = mapped_column(String(16))
    why_plausible: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(32), nullable=False)

    daily_set: Mapped[DailySet] = relationship(back_populates="cards")
    source: Mapped[Source] = relationship(lazy="selectin")


class Submission(IdMixin, Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("set_id", "user_id", name="set_user"),
        UniqueConstraint("set_id", "guest_id", name="set_guest"),
        CheckConstraint("(user_id IS NULL) <> (guest_id IS NULL)", name="one_owner"),
        CheckConstraint("array_length(confidences, 1) = 5", name="five_confidences"),
        CheckConstraint(
            "confidences[1] + confidences[2] + confidences[3] + confidences[4] + confidences[5]"
            " = 100",
            name="confidences_sum_100",
        ),
        CheckConstraint("0 <= ALL(confidences)", name="confidences_non_negative"),
        CheckConstraint(
            "dwell_ms IS NULL OR array_length(dwell_ms, 1) = 5", name="five_dwell_values"
        ),
    )

    set_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("daily_sets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    guest_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("guests.id", ondelete="CASCADE"), index=True
    )
    confidences: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger), nullable=False)
    dwell_ms: Mapped[list[int] | None] = mapped_column(ARRAY(Integer))
    score: Mapped[float | None] = mapped_column(Float)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class SetStats(Base):
    __tablename__ = "set_stats"

    set_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("daily_sets.id", ondelete="CASCADE"), primary_key=True
    )
    players: Mapped[int] = mapped_column(Integer, nullable=False)
    fooled_rate: Mapped[float | None] = mapped_column(Float)
    avg_score: Mapped[float | None] = mapped_column(Float)
    avg_confidences: Mapped[list[float]] = mapped_column(ARRAY(Float), nullable=False)
    most_suspected_truth_position: Mapped[int | None] = mapped_column(SmallInteger)
    avg_dwell_ms: Mapped[list[float] | None] = mapped_column(ARRAY(Float))
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class UserStats(Base):
    __tablename__ = "user_stats"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    games_scored: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_score: Mapped[float | None] = mapped_column(Float)
    best_score: Mapped[float | None] = mapped_column(Float)
    lies_caught: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # {"70": [kart_sayısı, yalan_çıkan], ...} — onluk kovalar (0, 10, ..., 90; 100 -> 90)
    calibration: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    # {"number": [görülen, kanılan], ...}
    mutations: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CardReport(IdMixin, CreatedAtMixin, Base):
    __tablename__ = "card_reports"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'accepted', 'dismissed')", name="status_valid"),
        CheckConstraint("(user_id IS NULL) <> (guest_id IS NULL)", name="one_owner"),
    )

    card_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cards.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    guest_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("guests.id", ondelete="CASCADE"))
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
