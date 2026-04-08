from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from sanic import Request
from sanic.exceptions import Unauthorized

from app.config import config


def create_access_token(user_id: int, is_admin: bool) -> str:
    """Create a JWT access token."""
    now = datetime.now(tz=timezone.utc)
    payload = {
        "sub": str(user_id),
        "is_admin": is_admin,
        "iat": now,
        "exp": now + timedelta(seconds=config.JWT_EXP_DELTA_SECONDS),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    try:
        payload = jwt.decode(
            token,
            config.JWT_SECRET,
            algorithms=[config.JWT_ALGORITHM],
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise Unauthorized("Token has expired.")
    except jwt.InvalidTokenError:
        raise Unauthorized("Invalid token.")


def get_token_from_request(request: Request) -> Optional[str]:
    """Extract Bearer token from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[len("Bearer "):]
    return None


def require_auth(request: Request) -> dict:
    """Validate token and return payload; raises Unauthorized on failure."""
    token = get_token_from_request(request)
    if not token:
        raise Unauthorized("Authentication required.")
    return decode_access_token(token)


def require_admin(request: Request) -> dict:
    """Validate token and ensure user is admin; raises Unauthorized otherwise."""
    payload = require_auth(request)
    if not payload.get("is_admin"):
        raise Unauthorized("Admin privileges required.")
    return payload
