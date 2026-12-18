"""Kalibrasyon notu: "yüzde 70 eminim" dediğin şeyler gerçekten %70 oranında mı çıkıyor?

`user_stats.calibration` kovaları: `{"0": [kart sayısı, yalan çıkan], ..., "90": [...]}`.
Beklenen kalibrasyon hatası (ECE) kovaların orta noktası ile gerçekleşen orana göre hesaplanır.
"""

MIN_GAMES_FOR_GRADE = 3
_GRADES: tuple[tuple[float, str], ...] = (
    (5.0, "A+"),
    (8.0, "A"),
    (12.0, "B+"),
    (16.0, "B"),
    (22.0, "C"),
)


def _midpoint(bucket: str) -> float:
    low = int(bucket)
    return 95.0 if low >= 90 else low + 5.0


def calibration_error(calibration: dict[str, list[int]]) -> float | None:
    """Yüzde puanı cinsinden ECE; veri yoksa None."""
    total = sum(n for n, _ in calibration.values())
    if total == 0:
        return None
    err = 0.0
    for bucket, (n, hits) in calibration.items():
        if n:
            err += n * abs(_midpoint(bucket) - 100.0 * hits / n)
    return round(err / total, 2)


def calibration_grade(calibration: dict[str, list[int]], games: int) -> str | None:
    if games < MIN_GAMES_FOR_GRADE:
        return None
    ece = calibration_error(calibration)
    if ece is None:
        return None
    for limit, grade in _GRADES:
        if ece <= limit:
            return grade
    return "D"
