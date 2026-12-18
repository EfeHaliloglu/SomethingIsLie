"""Claude ile LLMProvider. Her çağrı JSON şemalı (output_config.format) yapılır."""

import json
from typing import Any

import anthropic

from app.config import Settings
from app.llm.provider import LLMError, LLMRefused, LLMResult, Role

_FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    def __init__(self, settings: Settings, client: anthropic.AsyncAnthropic | None = None) -> None:
        self._settings = settings
        self._client = client or anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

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
        common: dict[str, Any] = {
            "max_tokens": max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        output_format: dict[str, Any] = {"type": "json_schema", "schema": schema}
        gen_cfg: Any = {"effort": "medium", "format": output_format}
        solver_cfg: Any = {"effort": "low", "format": output_format}
        try:
            if role == "generation":
                model = self._settings.llm_generation_model
                # Ret durumunda sunucu tarafı yedek model (kategoriye göre yönlendirilir).
                response: Any = await self._client.beta.messages.create(
                    model=model,
                    output_config=gen_cfg,
                    betas=[_FALLBACK_BETA],
                    fallbacks="default",
                    **common,
                )
            else:
                model = self._settings.llm_solver_model
                response = await self._client.messages.create(
                    model=model,
                    output_config=solver_cfg,
                    **common,
                )
        except anthropic.RateLimitError as exc:
            raise LLMError(f"{step}: hız sınırı") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"{step}: API hatası {exc.status_code}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError(f"{step}: bağlantı hatası") from exc

        if response.stop_reason == "refusal":
            raise LLMRefused(f"{step}: model reddetti")
        if response.stop_reason == "max_tokens":
            raise LLMError(f"{step}: yanıt max_tokens'ta kesildi")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise LLMError(f"{step}: metin bloğu yok")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMError(f"{step}: geçersiz JSON") from exc
        if not isinstance(data, dict):
            raise LLMError(f"{step}: JSON nesnesi bekleniyordu")
        usage = response.usage
        return LLMResult(
            data=data,
            tokens_in=int(usage.input_tokens or 0),
            tokens_out=int(usage.output_tokens or 0),
            model=str(getattr(response, "model", model)),
        )
