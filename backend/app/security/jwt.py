"""Access token'lar: HS256 JWT, başlıkta `kid`. Birden fazla anahtar doğrulamada kabul edilir."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt

from app.config import Settings

ALGORITHM = "HS256"


class InvalidToken(Exception):
    pass


@dataclass(frozen=True)
class AccessClaims:
    sub: uuid.UUID
    role: str
    jti: str
    exp: datetime


def create_access_token(settings: Settings, user_id: uuid.UUID, role: str) -> tuple[str, int]:
    """(token, saniye cinsinden ömür) döner."""
    now = datetime.now(UTC)
    lifetime = timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + lifetime,
        "jti": uuid.uuid4().hex,
    }
    kid = settings.jwt_current_kid
    token = jwt.encode(
        payload, settings.jwt_key_bytes(kid), algorithm=ALGORITHM, headers={"kid": kid}
    )
    return token, int(lifetime.total_seconds())


def decode_access_token(settings: Settings, token: str) -> AccessClaims:
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise InvalidToken("bozuk token") from exc
    kid = header.get("kid")
    if not isinstance(kid, str) or kid not in settings.jwt_keys:
        raise InvalidToken("bilinmeyen anahtar")
    try:
        data = jwt.decode(
            token,
            settings.jwt_key_bytes(kid),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "role", "iat", "exp", "jti"]},
        )
        return AccessClaims(
            sub=uuid.UUID(data["sub"]),
            role=str(data["role"]),
            jti=str(data["jti"]),
            exp=datetime.fromtimestamp(int(data["exp"]), UTC),
        )
    except (jwt.PyJWTError, ValueError, KeyError, TypeError) as exc:
        raise InvalidToken("geçersiz token") from exc
