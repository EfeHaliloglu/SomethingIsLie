"""Sürümlü LLM istemleri (`backend/prompts/<sürüm>/`) ve yanıt şemaları."""

from functools import lru_cache
from pathlib import Path
from typing import Any

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
# v2: baskı dili parametreli (tr/en), yanıt alanları dilden bağımsız adlandırıldı.
PROMPT_VERSION = "v2"
CATEGORIES = ["doga", "uzay", "bilim", "cografya", "tarih", "icat", "dil", "sanat"]
MUTATIONS = ["number", "date", "place", "person", "superlative", "cause"]

# Baskıya göre istemlere giren değerler. Kaynaklar her iki baskıda da İngilizce Vikipedi'dir;
# yalnızca kartların, düzeltmenin ve açıklamaların yazıldığı dil değişir.
EDITION_VALUES: dict[str, dict[str, str]] = {
    "tr": {
        "language": "Turkish",
        "audience": "Turkish",
        "style_rules": (
            '- no hedging words like "sanılanın aksine" or "ilginç bir şekilde";\n'
            "- natural Turkish, Turkish number formatting (1.642 metre, 224,7 gün), "
            "Turkish names for places when they exist."
        ),
    },
    "en": {
        "language": "English",
        "audience": "international English-speaking",
        "style_rules": (
            '- no hedging words like "contrary to popular belief" or "interestingly";\n'
            "- plain international English (no regional slang), standard number formatting "
            "(1,642 metres, 224.7 days), the common English names of places, metric units "
            "first."
        ),
    },
}


@lru_cache
def load(name: str, version: str = PROMPT_VERSION) -> str:
    return (PROMPTS_DIR / version / f"{name}.md").read_text(encoding="utf-8")


def render(name: str, lang: str = "tr", **values: Any) -> str:
    """İstemi baskının dil değerleriyle doldurur (istem kullanmıyorsa yok sayılır)."""
    return load(name).format(**EDITION_VALUES[lang], **values)


def _obj(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


EXTRACT_SCHEMA = _obj(
    {
        "facts": {
            "type": "array",
            "items": _obj(
                {
                    "claim": {"type": "string"},
                    "quote_pieces": {"type": "array", "items": {"type": "string"}},
                    "surprise": {"type": "integer"},
                    "category": {"type": "string", "enum": CATEGORIES},
                    "forbidden": {"type": "boolean"},
                }
            ),
        }
    }
)

MUTATE_SCHEMA = _obj(
    {
        "lie_claim": {"type": "string"},
        "mutation_type": {"type": "string", "enum": MUTATIONS},
        "why_plausible": {"type": "string"},
    }
)

WRITE_SET_SCHEMA = _obj(
    {
        "cards": {
            "type": "array",
            "items": _obj({"position": {"type": "integer"}, "text": {"type": "string"}}),
        },
        "true_text": {"type": "string"},
    }
)

CHECK_SCHEMA = _obj(
    {
        "verdicts": {
            "type": "array",
            "items": _obj(
                {
                    "position": {"type": "integer"},
                    "verdict": {"type": "string", "enum": ["supported", "contradicted", "unclear"]},
                    "reason": {"type": "string"},
                }
            ),
        }
    }
)

SOLVE_SCHEMA = _obj(
    {
        "confidences": {"type": "array", "items": {"type": "integer"}},
        "reasoning": {"type": "string"},
    }
)
