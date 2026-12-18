"""LLM sağlayıcı arayüzü. Sağlayıcı değiştirmek tek dosyalık iş: bu Protocol'ü uygula."""

from dataclasses import dataclass
from typing import Any, Literal, Protocol

Role = Literal["generation", "solver"]


class LLMError(Exception):
    """Çağrı başarısız ya da yanıt kullanılamaz (kesilmiş, bozuk JSON)."""


class LLMRefused(LLMError):
    """Model güvenlik gerekçesiyle reddetti."""


@dataclass(frozen=True)
class LLMResult:
    data: dict[str, Any]
    tokens_in: int
    tokens_out: int
    model: str


class LLMProvider(Protocol):
    async def generate_json(
        self,
        *,
        step: str,
        role: Role,
        system: str,
        prompt: str,
        schema: dict[str, Any],
        max_tokens: int = 8000,
    ) -> LLMResult:
        """`schema`'ya uyan bir JSON nesnesi döner (structured output)."""
        ...
