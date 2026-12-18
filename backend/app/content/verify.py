"""Alıntı doğrulaması: modelin "gerçekleri" ancak kaynak metinde birebir geçiyorsa kabul edilir.

Normalizasyon yalnızca biçimsel farkları siler (boşluk, tırnak/kısa çizgi türleri, Unicode
biçimleri); kelimeler ve sayılar birebir aynı olmalıdır.
"""

import re
import unicodedata

QUOTE_SEPARATOR = " […] "
MIN_PIECE_LEN = 20

_TRANSLATE = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u00a0": " ",
        "\u2009": " ",
        "\u202f": " ",
    }
)
_WS = re.compile(r"\s+")


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_TRANSLATE)
    return _WS.sub(" ", text).strip()


def split_quote(quote: str) -> list[str]:
    return [p.strip() for p in quote.split(QUOTE_SEPARATOR.strip()) if p.strip()]


def quote_in_source(quote: str | list[str], source_text: str) -> bool:
    pieces = split_quote(quote) if isinstance(quote, str) else [p.strip() for p in quote]
    if not pieces:
        return False
    haystack = normalize(source_text)
    for piece in pieces:
        needle = normalize(piece)
        if len(needle) < MIN_PIECE_LEN or needle not in haystack:
            return False
    return True


def join_quote(pieces: list[str]) -> str:
    return QUOTE_SEPARATOR.join(p.strip() for p in pieces)
