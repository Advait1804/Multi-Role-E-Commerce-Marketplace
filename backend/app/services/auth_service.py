"""Authentication service containing all business logic for identity, tokens, and hashing."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Tuple

import bcrypt
import jwt
from flask import current_app

from app.extensions import db
from app.middleware.auth_middleware import decode_jwt_token, token_blacklist
from app.middleware.error_handler import AppException
from app.models.cart_model import CartModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.utils.constants import ErrorCode, SupplierStatus, UserRole
from app.utils.validators import validate_login_payload, validate_register_payload


class AuthService:
    """Service encapsulating user registration, authentication, token lifecycle, and password hashing."""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a plaintext password using bcrypt with cost factor 12."""
        password_bytes = password.encode("utf-8")
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password_bytes, salt).decode("utf-8")

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify plaintext password against bcrypt hash."""
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

    @classmethod
    def generate_tokens(cls, user: UserModel) -> Tuple[str, str, int]:
        """Generate JWT access and refresh token pair for a user.

        Returns (access_token, refresh_token, expires_in_seconds).
        """
        secret = current_app.config.get("JWT_SECRET_KEY", current_app.config["SECRET_KEY"])
        now = datetime.now(timezone.utc)
        access_exp = now + timedelta(minutes=60)
        refresh_exp = now + timedelta(days=7)

        access_payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "type": "access",
            "jti": str(uuid.uuid4()),
            "iat": int(now.timestamp()),
            "exp": int(access_exp.timestamp()),
        }

        refresh_payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "type": "refresh",
            "jti": str(uuid.uuid4()),
            "iat": int(now.timestamp()),
            "exp": int(refresh_exp.timestamp()),
        }

        access_token = jwt.encode(access_payload, secret, algorithm="HS256")
        refresh_token = jwt.encode(refresh_payload, secret, algorithm="HS256")
        return access_token, refresh_token, 3600

    @classmethod
    def register_user(cls, raw_data: Dict[str, Any]) -> UserModel:
        """Register a new customer or supplier account.

        Public registration of admin users is strictly rejected.
        Suppliers are automatically set to 'pending' status.
        """
        data = validate_register_payload(raw_data)

        # Check for existing user with this email
        existing_user = db.session.query(UserModel).filter_by(email=data["email"]).first()
        if existing_user:
            raise AppException(
                message="An account with this email address already exists.",
                code=ErrorCode.CONFLICT.value,
                status_code=409,
            )

        # Hash password with bcrypt
        hashed_pw = cls.hash_password(data["password"])

        # Create user entity
        user = UserModel(
            email=data["email"],
            password_hash=hashed_pw,
            full_name=data["full_name"],
            role=data["role"],
            is_active=True,
        )
        db.session.add(user)

        # Role-specific setups
        if data["role"] == UserRole.SUPPLIER.value:
            supplier_profile = SupplierProfileModel(
                user=user,
                company_name=data["supplier_profile"]["company_name"],
                tax_id=data["supplier_profile"]["tax_id"],
                status=SupplierStatus.PENDING.value,
            )
            db.session.add(supplier_profile)
        elif data["role"] == UserRole.CUSTOMER.value:
            # Initialize empty cart for customer
            cart = CartModel(customer=user)
            db.session.add(cart)

        db.session.commit()
        return user

    @classmethod
    def login_user(cls, raw_data: Dict[str, Any]) -> Tuple[str, str, UserModel]:
        """Authenticate user and return (access_token, refresh_token, user)."""
        data = validate_login_payload(raw_data)

        user = db.session.query(UserModel).filter_by(email=data["email"]).first()
        if not user or not cls.verify_password(data["password"], user.password_hash):
            raise AppException(
                message="Invalid email or password.",
                code=ErrorCode.UNAUTHORIZED.value,
                status_code=401,
            )

        if not user.is_active:
            raise AppException(
                message="Account has been deactivated. Please contact support.",
                code=ErrorCode.FORBIDDEN.value,
                status_code=403,
            )

        access_token, refresh_token, _ = cls.generate_tokens(user)
        return access_token, refresh_token, user

    @classmethod
    def refresh_access_token(cls, refresh_token_str: str) -> Tuple[str, int]:
        """Issue a new access token using a valid refresh token."""
        if not refresh_token_str or not isinstance(refresh_token_str, str):
            raise AppException(
                message="Refresh token is required.",
                code=ErrorCode.VALIDATION_ERROR.value,
                status_code=400,
            )

        payload = decode_jwt_token(refresh_token_str, expected_type="refresh")
        user_id = int(payload.get("sub"))
        user = db.session.get(UserModel, user_id)
        if not user or not user.is_active:
            raise AppException(
                message="User associated with token is no longer active.",
                code=ErrorCode.UNAUTHORIZED.value,
                status_code=401,
            )

        # Issue new access token
        secret = current_app.config.get("JWT_SECRET_KEY", current_app.config["SECRET_KEY"])
        now = datetime.now(timezone.utc)
        access_exp = now + timedelta(minutes=60)
        access_payload = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role,
            "type": "access",
            "jti": str(uuid.uuid4()),
            "iat": int(now.timestamp()),
            "exp": int(access_exp.timestamp()),
        }
        new_access_token = jwt.encode(access_payload, secret, algorithm="HS256")
        return new_access_token, 3600

    @staticmethod
    def logout(token_str: str | None) -> None:
        """Revoke a token by placing its jti into the blacklist."""
        if not token_str:
            return

        try:
            # Decode token without verifying expiration to allow revoking expired/expiring tokens
            secret = current_app.config.get("JWT_SECRET_KEY", current_app.config["SECRET_KEY"])
            payload = jwt.decode(
                token_str, secret, algorithms=["HS256"], options={"verify_exp": False}
            )
            jti = payload.get("jti")
            if jti:
                token_blacklist.add(jti)
        except Exception:
            pass
