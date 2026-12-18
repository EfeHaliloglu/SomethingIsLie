import base64
import json

import pytest
from pydantic import ValidationError

from app.config import Settings


def _key() -> str:
    return base64.b64encode(b"x" * 64).decode()


def test_missing_required_settings_refuses_to_start(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("DATABASE_URL", "JWT_KEYS", "JWT_CURRENT_KID"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_current_kid_must_exist(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://x@y/z")
    monkeypatch.setenv("JWT_KEYS", json.dumps({"a": _key()}))
    monkeypatch.setenv("JWT_CURRENT_KID", "b")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


def test_short_jwt_key_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://x@y/z")
    monkeypatch.setenv("JWT_KEYS", json.dumps({"a": base64.b64encode(b"short").decode()}))
    monkeypatch.setenv("JWT_CURRENT_KID", "a")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]
