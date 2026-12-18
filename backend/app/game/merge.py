"""Misafir geçmişini kayıt olan kullanıcıya taşır. F2'de submissions tablosuyla doldurulur."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession


async def merge_guest_history(
    session: AsyncSession, guest_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    """F1: misafirin henüz taşınacak verisi yok."""
    return None
