"""Sürümlü LLM istemleri (`backend/prompts/<sürüm>/`) ve yanıt şemaları."""

from functools import lru_cache
from pathlib import Path
from typing import Any

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
PROMPT_VERSION = "v1"
CATEGORIES = ["doga", "uzay", "bilim", "cografya", "tarih", "icat", "dil", "sanat"]
MUTATIONS = ["number", "date", "place", "person", "superlative", "cause"]


@lru_cache
def load(name: str, version: str = PROMPT_VERSION) -> str:
    return (PROMPTS_DIR / version / f"{name}.md").read_text(encoding="utf-8")


def render(name: str, **values: Any) -> str:
    return load(name).format(**values)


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
        "why_plausible_tr": {"type": "string"},
    }
)

WRITE_SET_SCHEMA = _obj(
    {
        "cards": {
            "type": "array",
            "items": _obj({"position": {"type": "integer"}, "text_tr": {"type": "string"}}),
        },
        "true_text_tr": {"type": "string"},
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
