"""Password hashing and signed access tokens."""
import base64
import hashlib
import hmac
import json
import time

from config import SECRET_KEY, TOKEN_TTL_SECONDS


def hash_password(password: str) -> str:
    """Return the stored form of a password."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def check_password(password: str, stored: str) -> bool:
    return hmac.compare_digest(hash_password(password), stored)


def _sign(payload: bytes) -> str:
    return hmac.new(SECRET_KEY.encode("utf-8"), payload, hashlib.sha256).hexdigest()


def issue_token(user_id: int) -> str:
    """Create a signed token that identifies the user for TOKEN_TTL_SECONDS."""
    payload = json.dumps(
        {"uid": user_id, "exp": int(time.time()) + TOKEN_TTL_SECONDS}
    ).encode("utf-8")
    body = base64.urlsafe_b64encode(payload).decode("ascii")
    return f"{body}.{_sign(payload)}"


def verify_token(token: str):
    """Return the user id for a valid token, or None."""
    try:
        body, signature = token.split(".", 1)
        payload = base64.urlsafe_b64decode(body.encode("ascii"))
    except (ValueError, TypeError):
        return None
    if not hmac.compare_digest(signature, _sign(payload)):
        return None
    try:
        data = json.loads(payload)
    except ValueError:
        return None
    return data.get("uid")
