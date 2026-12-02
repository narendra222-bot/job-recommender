"""Simple email + password accounts.

- Passwords are hashed with scrypt and a random salt (never stored as text).
- Login gives a signed token (HMAC-SHA256) that the browser sends as
  "Authorization: Bearer <token>". Tokens last 30 days.
- The signing secret comes from JR_APP_SECRET, or is created once and kept in
  data/.app_secret (not committed).
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

TOKEN_DAYS = 30


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
    return hmac.compare_digest(digest.hex(), digest_hex)


def load_secret(configured: str, secret_file: Path) -> bytes:
    if configured:
        return configured.encode()
    if secret_file.exists():
        return secret_file.read_bytes().strip()
    secret_file.parent.mkdir(parents=True, exist_ok=True)
    value = secrets.token_hex(32).encode()
    secret_file.write_bytes(value)
    os.chmod(secret_file, 0o600)
    return value


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_token(user_id: int, secret: bytes, now: float | None = None) -> str:
    payload = _b64(json.dumps({"uid": user_id, "exp": int((now or time.time()) + TOKEN_DAYS * 86400)}).encode())
    sig = _b64(hmac.new(secret, payload.encode(), hashlib.sha256).digest())
    return f"{payload}.{sig}"


def read_token(token: str, secret: bytes, now: float | None = None) -> int | None:
    """User id from a valid, unexpired token; otherwise None."""
    try:
        payload, sig = token.split(".")
        expected = _b64(hmac.new(secret, payload.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(_unb64(payload))
        if data["exp"] < (now or time.time()):
            return None
        return int(data["uid"])
    except (ValueError, KeyError, TypeError):
        return None
