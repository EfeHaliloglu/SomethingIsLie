"""Testler için kayıtlı yanıtlar. Gerçek API'ye asla gitmez."""

from collections import defaultdict, deque
from collections.abc import Callable
from typing import Any

from app.llm.provider import LLMError, LLMResult, Role

Responder = dict[str, Any] | Callable[[str], dict[str, Any]]


class FakeProvider:
    """`queue(step, yanıt)` ile adım başına sıralı yanıtlar; yanıt bir fonksiyonsa prompt'u alır."""

    def __init__(self) -> None:
        self._queues: dict[str, deque[Responder]] = defaultdict(deque)
        self.calls: list[tuple[str, Role, str]] = []

    def queue(self, step: str, *responses: Responder) -> "FakeProvider":
        self._queues[step].extend(responses)
        return self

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
        self.calls.append((step, role, prompt))
        q = self._queues.get(step)
        if not q:
            raise LLMError(f"FakeProvider: '{step}' için kayıtlı yanıt yok")
        r = q.popleft() if len(q) > 1 else q[0]
        data = r(prompt) if callable(r) else r
        return LLMResult(data=data, tokens_in=100, tokens_out=50, model=f"fake-{role}")
