"""AnthropicProvider: istek biçimi ve hata yolları (sahte istemci; ağ yok)."""

import json
from types import SimpleNamespace
from typing import Any

import pytest

from app.config import get_settings
from app.llm.anthropic_provider import AnthropicProvider
from app.llm.provider import LLMError, LLMRefused


class _Recorder:
    def __init__(self, response: Any) -> None:
        self.response = response
        self.kwargs: dict[str, Any] = {}

    async def create(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        return self.response


def _resp(text: str | None, stop: str = "end_turn") -> Any:
    content = [SimpleNamespace(type="thinking", thinking="")]
    if text is not None:
        content.append(SimpleNamespace(type="text", text=text))
    return SimpleNamespace(
        stop_reason=stop,
        content=content,
        usage=SimpleNamespace(input_tokens=11, output_tokens=7),
        model="m",
    )


def _provider(response: Any) -> tuple[AnthropicProvider, _Recorder, _Recorder]:
    beta, plain = _Recorder(response), _Recorder(response)
    client = SimpleNamespace(messages=plain, beta=SimpleNamespace(messages=beta))
    return AnthropicProvider(get_settings(), client=client), beta, plain  # type: ignore[arg-type]


SCHEMA = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}


async def _call(p: AnthropicProvider, role: str = "generation") -> Any:
    return await p.generate_json(step="s", role=role, system="sys", prompt="p", schema=SCHEMA)  # type: ignore[arg-type]


async def test_generation_uses_sonnet_structured_output_and_fallbacks(app) -> None:  # type: ignore[no-untyped-def]
    p, beta, plain = _provider(_resp(json.dumps({"ok": 1})))
    result = await _call(p)
    assert result.data == {"ok": 1} and result.tokens_in == 11 and result.tokens_out == 7
    assert beta.kwargs["model"] == "claude-sonnet-5-5"
    assert beta.kwargs["output_config"]["format"] == {"type": "json_schema", "schema": SCHEMA}
    assert beta.kwargs["fallbacks"] == "default"
    assert "thinking" not in beta.kwargs and "temperature" not in beta.kwargs
    assert plain.kwargs == {}


async def test_solver_uses_haiku_low_effort(app) -> None:  # type: ignore[no-untyped-def]
    p, beta, plain = _provider(_resp(json.dumps({"ok": 1})))
    await _call(p, role="solver")
    assert plain.kwargs["model"] == "claude-haiku-5-5"
    assert plain.kwargs["output_config"]["effort"] == "low"
    assert beta.kwargs == {}


@pytest.mark.parametrize(
    ("response", "exc"),
    [
        (_resp(None, stop="refusal"), LLMRefused),
        (_resp('{"a": 1', stop="max_tokens"), LLMError),
        (_resp("not json"), LLMError),
        (_resp("[1, 2]"), LLMError),
        (_resp(None), LLMError),
    ],
)
async def test_unusable_responses_raise(app, response: Any, exc: type[Exception]) -> None:  # type: ignore[no-untyped-def]
    p, _, _ = _provider(response)
    with pytest.raises(exc):
        await _call(p)
