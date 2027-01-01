"""Authentication response serializers adhering to the standard envelope."""

from typing import Any, Dict

from app.models.user_model import UserModel
from app.utils.constants import UserRole


def serialize_user_profile(user: UserModel) -> Dict[str, Any]:
    """Serialize user entity ensuring password_hash is strictly never exposed."""
    profile: Dict[str, Any] = {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }

    if user.role == UserRole.SUPPLIER.value and user.supplier_profile:
        sp = user.supplier_profile
        profile["supplier_profile"] = {
            "id": sp.id,
            "company_name": sp.company_name,
            "tax_id": sp.tax_id,
            "status": sp.status,
            "approved_at": sp.approved_at.isoformat() if sp.approved_at else None,
        }

    return profile


def render_registration_response(user: UserModel) -> Dict[str, Any]:
    """Format standard envelope for registration success."""
    data = serialize_user_profile(user)
    if user.role == UserRole.SUPPLIER.value:
        data["supplier_status"] = (
            user.supplier_profile.status if user.supplier_profile else "pending"
        )
        message = "Supplier account registered successfully. Approval is pending admin review."
    else:
        message = "Customer account registered successfully."

    return {
        "success": True,
        "data": data,
        "message": message,
    }


def render_login_response(
    access_token: str,
    refresh_token: str,
    user: UserModel,
    expires_in: int = 3600,
) -> Dict[str, Any]:
    """Format standard envelope for login success with tokens and sanitized user."""
    return {
        "success": True,
        "data": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": expires_in,
            "user": serialize_user_profile(user),
        },
        "message": "Login successful.",
    }


def render_token_refresh_response(access_token: str, expires_in: int = 3600) -> Dict[str, Any]:
    """Format standard envelope for token refresh success."""
    return {
        "success": True,
        "data": {
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": expires_in,
        },
        "message": "Access token refreshed successfully.",
    }


def render_user_me_response(user: UserModel) -> Dict[str, Any]:
    """Format standard envelope for current user /me endpoint."""
    return {
        "success": True,
        "data": serialize_user_profile(user),
    }
