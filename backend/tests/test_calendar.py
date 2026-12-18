"""Oyun günü 09.00 (Europe/Istanbul) ile 09.00 arasıdır."""

from datetime import UTC, date, datetime

from app.game.calendar import game_date, is_revealed, publish_at, reveal_at


def utc(y: int, m: int, d: int, h: int, mi: int = 0) -> datetime:
    return datetime(y, m, d, h, mi, tzinfo=UTC)


def test_before_nine_istanbul_is_previous_game_day() -> None:
    # İstanbul UTC+3: 05:59 UTC = 08:59 İstanbul
    assert game_date(utc(2026, 12, 19, 5, 59)) == date(2026, 12, 18)
    assert game_date(utc(2026, 12, 19, 6, 0)) == date(2026, 12, 19)


def test_late_night_utc_crosses_istanbul_midnight() -> None:
    # 22:30 UTC 18 Aralık = 01:30 İstanbul 19 Aralık -> hâlâ 18'in oyunu
    assert game_date(utc(2026, 12, 18, 22, 30)) == date(2026, 12, 18)


def test_publish_and_reveal_times() -> None:
    d = date(2026, 12, 18)
    assert publish_at(d) == utc(2026, 12, 18, 6)
    assert reveal_at(d) == utc(2026, 12, 19, 6)
    assert not is_revealed(d, utc(2026, 12, 19, 5, 59))
    assert is_revealed(d, utc(2026, 12, 19, 6, 0))
