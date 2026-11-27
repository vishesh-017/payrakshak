"""Authentication and role-based access helpers for PAYRAKHSHAK.

Uses Python standard library HMAC-SHA256 signed bearer tokens and PBKDF2
password hashes so the same code runs locally and inside AWS Lambda.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time

_SECRET = os.environ.get("PAYRAKH_AUTH_SECRET", "payrakhshak-civic-intel-2026-hmac-key").encode("utf-8")
_USERNAME_RE = re.compile(r"^[a-z0-9._-]{3,32}$")


def hash_password(password: str, salt: str | None = None) -> str:
    """Return salted PBKDF2-HMAC-SHA256 hash string."""
    salt_val = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_val.encode("utf-8"), 60_000).hex()
    return f"{salt_val}${digest}"


def verify_password(password: str, stored: str) -> bool:
    """Verify a plaintext password against a stored salt$digest string."""
    if "$" not in stored:
        return False
    salt_val, _ = stored.split("$", 1)
    expected = hash_password(password, salt_val)
    return hmac.compare_digest(expected, stored)


DEFAULT_USERS: dict[str, dict] = {
    "admin": {
        "username": "admin",
        "name": "Inspector Aarav Sharma",
        "title": "Nodal Cyber Analyst",
        "role": "admin",
        "password_hash": hash_password("admin@2026", "pkadmin2026"),
    },
    "citizen": {
        "username": "citizen",
        "name": "Aanya Verma",
        "title": "Citizen Portal User",
        "role": "user",
        "password_hash": hash_password("user@2026", "pkuser2026"),
    },
}


def public_user(user: dict) -> dict:
    """Return user metadata safe for API responses and tokens."""
    return {
        "username": user["username"],
        "name": user["name"],
        "title": user.get("title") or ("Fraud Analyst" if user["role"] == "admin" else "Citizen Portal User"),
        "role": user["role"],
    }


def find_user(username: str, extra_users: list[dict] | None = None) -> dict | None:
    key = (username or "").strip().lower()
    if key in DEFAULT_USERS:
        return DEFAULT_USERS[key]
    for item in extra_users or []:
        if item.get("username", "").lower() == key:
            return item
    return None


def authenticate(username: str, password: str, extra_users: list[dict] | None = None) -> dict | None:
    user = find_user(username, extra_users)
    if user is None:
        return None
    if not verify_password(password or "", user.get("password_hash", "")):
        return None
    return public_user(user)


def register_user(username: str, password: str, name: str, extra_users: list[dict]) -> dict:
    clean_username = (username or "").strip().lower()
    clean_name = " ".join((name or "").split())
    if not _USERNAME_RE.match(clean_username):
        raise ValueError("Username must be 3-32 characters (letters, numbers, ., _, -).")
    if len(password or "") < 6:
        raise ValueError("Password must be at least 6 characters long.")
    if not 2 <= len(clean_name) <= 60:
        raise ValueError("Full name must be between 2 and 60 characters.")
    if find_user(clean_username, extra_users) is not None:
        raise ValueError("An account with this username already exists.")
    record = {
        "username": clean_username,
        "name": clean_name,
        "title": "Citizen Portal User",
        "role": "user",
        "password_hash": hash_password(password),
    }
    extra_users.append(record)
    return public_user(record)


def issue_token(user: dict, ttl_seconds: int = 86400 * 7) -> str:
    payload = {
        "sub": user["username"],
        "name": user["name"],
        "title": user.get("title", ""),
        "role": user["role"],
        "exp": int(time.time()) + ttl_seconds,
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    body = _b64encode(raw)
    sig = _sign(body)
    return f"{body}.{sig}"


def verify_token(token: str) -> dict | None:
    if not token or "." not in token:
        return None
    try:
        body, sig = token.split(".", 1)
        if not hmac.compare_digest(_sign(body), sig):
            return None
        payload = json.loads(_b64decode(body).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        role = payload.get("role")
        if role not in {"admin", "user"}:
            return None
        return {
            "username": payload["sub"],
            "name": payload.get("name") or payload["sub"],
            "title": payload.get("title") or ("Fraud Analyst" if role == "admin" else "Citizen Portal User"),
            "role": role,
        }
    except Exception:
        return None


def extract_bearer(headers: dict | None) -> str | None:
    if not headers:
        return None
    for key, value in headers.items():
        if key.lower() == "authorization" and isinstance(value, str):
            parts = value.strip().split(None, 1)
            if len(parts) == 2 and parts[0].lower() == "bearer":
                return parts[1].strip()
    return None


def _sign(body: str) -> str:
    digest = hmac.new(_SECRET, body.encode("utf-8"), hashlib.sha256).digest()
    return _b64encode(digest)


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)
