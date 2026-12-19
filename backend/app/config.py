"""Uygulama ayarları. Tüm sırlar ortam değişkenlerinden / .env'den okunur."""

import base64
import binascii
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str
    jwt_keys: dict[str, str]
    jwt_current_kid: str
    access_token_minutes: int = Field(default=10, ge=1, le=60)
    refresh_token_days: int = Field(default=7, ge=1, le=30)
    admin_api_key_hash: str | None = None
    anthropic_api_key: str | None = None
    llm_generation_model: str = "claude-sonnet-5-5"
    llm_solver_model: str = "claude-haiku-5-5"
    public_origin: str = "http://localhost:5173"
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    telegram_public_bot_token: str | None = None
    bot_api_base: str = "http://api:8000"
    bot_api_key: str | None = None
    bot_state_path: str = "/data/bot-state.json"
    timezone: str = "Europe/Istanbul"
    # Etkin içerik baskıları: yedek kontrolü ve haftalık üretim bunlar için çalışır.
    # Örnek: EDITIONS='["tr","en"]'
    editions: list[Literal["tr", "en"]] = Field(default=["tr"], min_length=1)
    rate_limit_enabled: bool = True

    @field_validator("jwt_keys")
    @classmethod
    def _keys_strong(cls, v: dict[str, str]) -> dict[str, str]:
        if not v:
            raise ValueError("JWT_KEYS en az bir anahtar içermeli")
        for kid, key in v.items():
            try:
                raw = base64.b64decode(key, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ValueError(f"JWT anahtarı {kid!r} geçerli base64 değil") from exc
            if len(raw) < 32:
                raise ValueError(f"JWT anahtarı {kid!r} en az 32 bayt olmalı")
        return v

    @model_validator(mode="after")
    def _current_kid_exists(self) -> "Settings":
        if self.jwt_current_kid not in self.jwt_keys:
            raise ValueError("JWT_CURRENT_KID, JWT_KEYS içinde yok")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def jwt_key_bytes(self, kid: str) -> bytes:
        return base64.b64decode(self.jwt_keys[kid])


@lru_cache
def get_settings() -> Settings:
    return Settings()
