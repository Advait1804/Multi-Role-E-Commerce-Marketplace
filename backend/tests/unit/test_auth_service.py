"""Unit tests for AuthService business logic and token management."""

import pytest

from app.middleware.auth_middleware import decode_jwt_token
from app.middleware.error_handler import AppException
from app.models.user_model import UserModel
from app.services.auth_service import AuthService
from app.utils.constants import SupplierStatus, UserRole
from app.utils.validators import ValidationError


def test_password_hashing():
    """Verify bcrypt hashing and verification."""
    password = "SecurePassword123!"
    hashed = AuthService.hash_password(password)
    assert hashed != password
    assert AuthService.verify_password(password, hashed) is True
    assert AuthService.verify_password("WrongPassword!", hashed) is False


def test_generate_and_decode_tokens(app):
    """Verify JWT access and refresh token claims and expiration."""
    with app.app_context():
        user = UserModel(
            id=42,
            email="testuser@example.com",
            password_hash="dummy_hash",
            full_name="Test User",
            role=UserRole.CUSTOMER.value,
        )
        access_tok, refresh_tok, expires_in = AuthService.generate_tokens(user)
        assert expires_in == 3600

        access_payload = decode_jwt_token(access_tok, expected_type="access")
        assert access_payload["sub"] == "42"
        assert access_payload["email"] == "testuser@example.com"
        assert access_payload["role"] == "customer"
        assert access_payload["type"] == "access"

        refresh_payload = decode_jwt_token(refresh_tok, expected_type="refresh")
        assert refresh_payload["sub"] == "42"
        assert refresh_payload["type"] == "refresh"


def test_register_customer(app):
    """Verify customer registration creates user and shopping cart."""
    with app.app_context():
        payload = {
            "email": "customer_unit@example.com",
            "password": "Password123!",
            "full_name": "Unit Customer",
            "role": "customer",
        }
        user = AuthService.register_user(payload)
        assert user.id is not None
        assert user.email == "customer_unit@example.com"
        assert user.role == UserRole.CUSTOMER.value
        assert user.cart is not None
        assert user.supplier_profile is None


def test_register_supplier_starts_pending(app):
    """Verify supplier registration creates profile with status 'pending'."""
    with app.app_context():
        payload = {
            "email": "supplier_unit@example.com",
            "password": "Password123!",
            "full_name": "Unit Supplier",
            "role": "supplier",
            "supplier_profile": {
                "company_name": "Unit Electronics Corp",
                "tax_id": "GSTIN998877",
            },
        }
        user = AuthService.register_user(payload)
        assert user.id is not None
        assert user.role == UserRole.SUPPLIER.value
        assert user.supplier_profile is not None
        assert user.supplier_profile.status == SupplierStatus.PENDING.value
        assert user.supplier_profile.company_name == "Unit Electronics Corp"


def test_public_admin_registration_rejected(app):
    """Verify public signup cannot create an admin account."""
    with app.app_context():
        payload = {
            "email": "fake_admin@example.com",
            "password": "Password123!",
            "full_name": "Fake Admin",
            "role": "admin",
        }
        with pytest.raises(ValidationError) as exc_info:
            AuthService.register_user(payload)
        assert "Admin accounts cannot be registered publicly" in str(exc_info.value.message)


def test_register_duplicate_email(app):
    """Verify registering an existing email raises conflict."""
    with app.app_context():
        payload = {
            "email": "dup@example.com",
            "password": "Password123!",
            "full_name": "First User",
            "role": "customer",
        }
        AuthService.register_user(payload)

        with pytest.raises(AppException) as exc_info:
            AuthService.register_user(payload)
        assert exc_info.value.status_code == 409


def test_login_success_and_failure(app):
    """Verify login authentication."""
    with app.app_context():
        payload = {
            "email": "login_unit@example.com",
            "password": "Password123!",
            "full_name": "Login User",
            "role": "customer",
        }
        AuthService.register_user(payload)

        # Successful login
        access_tok, refresh_tok, user = AuthService.login_user(
            {
                "email": "login_unit@example.com",
                "password": "Password123!",
            }
        )
        assert access_tok is not None
        assert refresh_tok is not None
        assert user.email == "login_unit@example.com"

        # Invalid password
        with pytest.raises(AppException) as exc_info:
            AuthService.login_user(
                {
                    "email": "login_unit@example.com",
                    "password": "WrongPassword123!",
                }
            )
        assert exc_info.value.status_code == 401


def test_token_refresh_and_logout_revocation(app):
    """Verify token refresh and token blacklist revocation."""
    with app.app_context():
        payload = {
            "email": "token_flow@example.com",
            "password": "Password123!",
            "full_name": "Token User",
            "role": "customer",
        }
        user = AuthService.register_user(payload)
        access_tok, refresh_tok, _ = AuthService.generate_tokens(user)

        # Refresh
        new_access_tok, expires_in = AuthService.refresh_access_token(refresh_tok)
        assert new_access_tok is not None
        assert expires_in == 3600

        # Logout revokes access token
        AuthService.logout(new_access_tok)
        with pytest.raises(AppException) as exc_info:
            decode_jwt_token(new_access_tok, expected_type="access")
        assert exc_info.value.status_code == 401
        assert "revoked" in exc_info.value.message
