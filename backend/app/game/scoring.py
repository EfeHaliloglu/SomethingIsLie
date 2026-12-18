"""Puanlama: puan = 100 × (1 − Σ(pᵢ − yᵢ)² / 2). Proper scoring rule: dürüst olmak en kârlı."""

from collections.abc import Sequence

CARD_COUNT = 5
TOTAL_CONFIDENCE = 100


def validate_confidences(confidences: Sequence[int]) -> None:
    if len(confidences) != CARD_COUNT:
        raise ValueError("tam 5 güven değeri gerekli")
    if any(c < 0 or c > TOTAL_CONFIDENCE for c in confidences):
        raise ValueError("güven değerleri 0-100 arasında olmalı")
    if sum(confidences) != TOTAL_CONFIDENCE:
        raise ValueError("güvenlerin toplamı 100 olmalı")


def brier_score(confidences: Sequence[int], lie_position: int) -> float:
    validate_confidences(confidences)
    if not 1 <= lie_position <= CARD_COUNT:
        raise ValueError("yalan konumu 1-5 arasında olmalı")
    total = 0.0
    for i, c in enumerate(confidences, start=1):
        p = c / TOTAL_CONFIDENCE
        y = 1.0 if i == lie_position else 0.0
        total += (p - y) ** 2
    return round(100 * (1 - total / 2), 2)


def is_fooled(confidences: Sequence[int], lie_position: int) -> bool:
    """Yalana verilen güven en yüksek değerden düşükse oyuncu kanmıştır."""
    return confidences[lie_position - 1] < max(confidences)
