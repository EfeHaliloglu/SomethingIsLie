"""Brier tabanlı puanlama: roadmap tablosundaki değerler."""

import pytest

from app.game.scoring import brier_score, is_fooled


@pytest.mark.parametrize(
    ("confidences", "lie", "expected"),
    [
        ([100, 0, 0, 0, 0], 1, 100.0),
        ([100, 0, 0, 0, 0], 2, 0.0),
        ([60, 10, 10, 10, 10], 1, 90.0),
        ([60, 10, 10, 10, 10], 3, 40.0),
        ([20, 20, 20, 20, 20], 4, 60.0),
        ([0, 0, 50, 50, 0], 3, 75.0),
    ],
)
def test_brier_score_matches_table(confidences: list[int], lie: int, expected: float) -> None:
    assert brier_score(confidences, lie) == pytest.approx(expected)


def test_honesty_is_the_best_strategy() -> None:
    """%70 emin olan oyuncu için beklenen puan, dürüst dağıtımda en yüksek olmalı."""
    belief = [70, 10, 10, 5, 5]

    def expected(dist: list[int]) -> float:
        return sum(belief[i] / 100 * brier_score(dist, i + 1) for i in range(5))

    honest = expected(belief)
    for other in ([100, 0, 0, 0, 0], [50, 20, 10, 10, 10], [20, 20, 20, 20, 20]):
        assert honest > expected(other)


@pytest.mark.parametrize(
    "bad", [[50, 50], [10, 10, 10, 10, 10], [-10, 50, 20, 20, 20], [101, 0, 0, 0, -1]]
)
def test_rejects_invalid_distributions(bad: list[int]) -> None:
    with pytest.raises(ValueError):
        brier_score(bad, 1)


def test_is_fooled_when_lie_is_not_top_pick() -> None:
    assert is_fooled([10, 60, 10, 10, 10], 1)
    assert not is_fooled([60, 10, 10, 10, 10], 1)
    assert not is_fooled(
        [40, 40, 10, 5, 5], 2
    )  # beraberlikte yalanı en üstte tutan kanmamış sayılır
