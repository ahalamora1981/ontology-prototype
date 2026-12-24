"""Stateless HMAC-signed PIN access gate for OntoBI Studio."""

from __future__ import annotations

import hashlib
import hmac
import time

from fastapi import Cookie, Header, HTTPException

from app.config import settings

COOKIE_NAME = "ontobi_pin_session"
TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 days


def is_pin_enabled() -> bool:
    return bool(settings.app_access_pin)


def _signing_key() -> bytes:
    # Derive deterministic signing key from configured PIN so stateless tokens survive Cloud Run cold starts
    return hashlib.sha256(f"ontobi-pin-gate::{settings.app_access_pin}".encode("utf-8")).digest()


def verify_pin(candidate: str) -> bool:
    if not is_pin_enabled():
        return True
    return hmac.compare_digest(candidate.strip(), settings.app_access_pin)


def issue_token() -> str:
    exp = int(time.time()) + TOKEN_TTL_SECONDS
    payload = f"v1.{exp}"
    sig = hmac.new(_signing_key(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def verify_token(token: str | None) -> bool:
    if not is_pin_enabled():
        return True
    if not token:
        return False
    parts = token.strip().split(".")
    if len(parts) != 3 or parts[0] != "v1":
        return False
    try:
        exp = int(parts[1])
    except ValueError:
        return False
    if exp < int(time.time()):
        return False
    payload = f"{parts[0]}.{parts[1]}"
    expected = hmac.new(_signing_key(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(parts[2], expected)


async def require_pin_auth(
    x_ontobi_token: str | None = Header(default=None, alias="X-OntoBI-Token"),
    cookie_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
) -> None:
    if not is_pin_enabled():
        return
    token = x_ontobi_token or cookie_token
    if not verify_token(token):
        raise HTTPException(status_code=401, detail="PIN authentication required")
