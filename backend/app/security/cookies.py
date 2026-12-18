"""Çerez adları ve ayarları. Refresh çerezi sadece auth uçlarına gider."""

from datetime import datetime

from fastapi import Response

REFRESH_COOKIE = "gy_refresh"
REFRESH_COOKIE_PATH = "/api/v1/auth"
GUEST_COOKIE = "gy_guest"
GUEST_COOKIE_PATH = "/api"
GUEST_COOKIE_MAX_AGE = 60 * 60 * 24 * 400


def set_refresh_cookie(response: Response, token: str, expires_at: datetime) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        expires=expires_at,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=True,
        samesite="strict",
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        REFRESH_COOKIE, path=REFRESH_COOKIE_PATH, httponly=True, secure=True, samesite="strict"
    )


def set_guest_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        GUEST_COOKIE,
        token,
        max_age=GUEST_COOKIE_MAX_AGE,
        path=GUEST_COOKIE_PATH,
        httponly=True,
        secure=True,
        samesite="strict",
    )
