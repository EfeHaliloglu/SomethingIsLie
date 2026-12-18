"""Misafir kimliği. Token HttpOnly çerezde durur, sunucuda yalnızca SHA-256 hash'i saklanır."""

from fastapi import APIRouter, Response, status

from app.db import SessionDep
from app.models import Guest
from app.schemas.auth import GuestOut
from app.security.cookies import set_guest_cookie
from app.security.deps import OptionalGuestDep
from app.security.tokens import new_opaque_token, sha256_hex

router = APIRouter(tags=["guests"])


@router.post("/guests", status_code=status.HTTP_201_CREATED)
async def create_guest(
    response: Response, session: SessionDep, existing: OptionalGuestDep
) -> GuestOut:
    if existing is not None:
        response.status_code = status.HTTP_200_OK
        return GuestOut(guest_id=existing.id)
    raw = new_opaque_token()
    guest = Guest(token_hash=sha256_hex(raw))
    session.add(guest)
    await session.commit()
    set_guest_cookie(response, raw)
    return GuestOut(guest_id=guest.id)
