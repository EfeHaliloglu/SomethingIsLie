"""Birebir alıntı kontrolü: uydurma "gerçekler" bu filtrede kalır."""

from app.content.verify import join_quote, normalize, quote_in_source

SOURCE = (
    "Octopuses have three hearts; a systemic heart and two branchial hearts.\n"
    "The cheetah\u2019s top speed is 93\u2013104 km/h (58\u201365 mph). It hunts by day."
)


def test_exact_and_formatting_insensitive_match() -> None:
    assert quote_in_source("Octopuses have three hearts", SOURCE)
    assert quote_in_source("The cheetah's top speed is 93-104 km/h", SOURCE)
    assert quote_in_source("Octopuses   have\nthree hearts", SOURCE)


def test_changed_words_or_numbers_fail() -> None:
    assert not quote_in_source("Octopuses have four hearts", SOURCE)
    assert not quote_in_source("The cheetah's top speed is 93-114 km/h", SOURCE)
    assert not quote_in_source("Squids have three hearts and blue blood", SOURCE)


def test_multi_piece_quotes_require_every_piece() -> None:
    ok = join_quote(["Octopuses have three hearts", "It hunts by day."[:-1] + " by day"])
    assert not quote_in_source(ok, SOURCE)
    good = join_quote(["Octopuses have three hearts", "top speed is 93-104 km/h"])
    assert quote_in_source(good, SOURCE)
    assert quote_in_source(["Octopuses have three hearts", "top speed is 93-104 km/h"], SOURCE)


def test_too_short_pieces_rejected() -> None:
    assert not quote_in_source("three", SOURCE)
    assert not quote_in_source("", SOURCE)


def test_normalize_keeps_words() -> None:
    assert normalize("A\u00a0\u201cquote\u201d \u2014 here") == 'A "quote" - here'
