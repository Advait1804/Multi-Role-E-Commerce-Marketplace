"""JWT authentication middleware and token lifecycle helpers."""

import threading
from typing import Any, Dict, Optional, Set

import jwt
from flask import current_app, g, request

from app.extensions import db
from app.middleware.error_handler import AppException
from app.models.user_model import UserModel
from app.utils.constants import ErrorCode


class TokenBlacklist:
    """Thread-safe in-memory registry of revoked JWT token identifiers (jti)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._blacklisted_jtis: Set[str] = set()

    def add(self, jti: str) -> None:
        """Mark a token as revoked."""
        with self._lock:
            self._blacklisted_jtis.add(jti)

    def is_blacklisted(self, jti: str) -> bool:
        """Check if a token has been revoked."""
        with self._lock:
            return jti in self._blacklisted_jtis

    def clear(self) -> None:
        """Clear blacklist (for test suite cleanup)."""
        with self._lock:
            self._blacklisted_jtis.clear()


token_blacklist = TokenBlacklist()


def extract_bearer_token() -> Optional[str]:
    """Extract Bearer token from HTTP Authorization header."""
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        return None

    parts = auth_header.strip().split(" ")
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None


def decode_jwt_token(token_str: str, expected_type: str = "access") -> Dict[str, Any]:
    """Decode and validate a JWT token string.

    Raises AppException with 401 status on expiration or invalid signature/jti.
    """
    secret = current_app.config.get("JWT_SECRET_KEY", current_app.config["SECRET_KEY"])
    try:
        payload = jwt.decode(token_str, secret, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise AppException(
            "Token has expired. Please log in again.",
            code=ErrorCode.UNAUTHORIZED.value,
            status_code=401,
        )
    except jwt.InvalidTokenError:
        raise AppException(
            "Invalid authentication token.", code=ErrorCode.UNAUTHORIZED.value, status_code=401
        )

    jti = payload.get("jti")
    if jti and token_blacklist.is_blacklisted(jti):
        raise AppException(
            "Token has been revoked.", code=ErrorCode.UNAUTHORIZED.value, status_code=401
        )

    token_type = payload.get("type", "access")
    if token_type != expected_type:
        raise AppException(
            f"Invalid token type: expected '{expected_type}', got '{token_type}'.",
            code=ErrorCode.UNAUTHORIZED.value,
            status_code=401,
        )

    return payload


def get_current_user_from_request() -> Optional[UserModel]:
    """Extract authenticated user and attach to flask.g.current_user."""
    token = extract_bearer_token()
    if not token:
        g.current_user = None
        return None

    payload = decode_jwt_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        g.current_user = None
        return None

    try:
        user = db.session.get(UserModel, int(user_id))
        if user:
            db.session.refresh(user)
            if user.supplier_profile:
                db.session.refresh(user.supplier_profile)
    except Exception:
        g.current_user = None
        return None
    if not user or not user.is_active:
        g.current_user = None
        return None

    g.current_user = user
    g.token_payload = payload
    return user
