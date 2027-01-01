"""Input validation routines for authentication and user payloads."""

import re
from typing import Any, Dict

from app.middleware.error_handler import AppException
from app.utils.constants import ErrorCode, UserRole

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")


class ValidationError(AppException):
    """Exception raised when request payload fails schema validation."""

    def __init__(self, message: str, details: Dict[str, Any] | None = None):
        super().__init__(
            message=message,
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details=details or {},
        )


def validate_register_payload(data: Any) -> Dict[str, Any]:
    """Validate user registration payload for customer or supplier."""
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object")

    details: Dict[str, str] = {}

    # Email validation
    email = data.get("email")
    if not email or not isinstance(email, str) or not EMAIL_REGEX.match(email.strip()):
        details["email"] = "A valid email address is required."

    # Password validation
    password = data.get("password")
    if not password or not isinstance(password, str) or len(password) < 8:
        details["password"] = "Password must be at least 8 characters long."
    elif not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        details["password"] = "Password must contain at least one letter and one number."

    # Full name validation
    full_name = data.get("full_name")
    if not full_name or not isinstance(full_name, str) or len(full_name.strip()) < 2:
        details["full_name"] = "Full name must be at least 2 characters long."

    # Role validation - strictly customer or supplier
    role = data.get("role")
    if not role or not isinstance(role, str):
        details["role"] = "Role is required."
    else:
        role = role.strip().lower()
        if role == UserRole.ADMIN.value:
            details["role"] = "Admin accounts cannot be registered publicly. Use the CLI tool."
        elif role not in (UserRole.CUSTOMER.value, UserRole.SUPPLIER.value):
            details["role"] = f"Invalid role '{role}'. Allowed roles are 'customer' or 'supplier'."

    # Supplier profile validation
    if role == UserRole.SUPPLIER.value:
        profile = data.get("supplier_profile")
        if not profile or not isinstance(profile, dict):
            details["supplier_profile"] = (
                "supplier_profile object is required for supplier accounts."
            )
        else:
            company_name = profile.get("company_name")
            tax_id = profile.get("tax_id")
            if (
                not company_name
                or not isinstance(company_name, str)
                or len(company_name.strip()) < 2
            ):
                details["supplier_profile.company_name"] = (
                    "Company name must be at least 2 characters."
                )
            if not tax_id or not isinstance(tax_id, str) or len(tax_id.strip()) < 3:
                details["supplier_profile.tax_id"] = (
                    "Tax ID (e.g. GSTIN) must be at least 3 characters."
                )

    if details:
        first_error = next(iter(details.values()))
        raise ValidationError(message=first_error, details=details)

    sanitized = {
        "email": email.strip().lower(),
        "password": password,
        "full_name": full_name.strip(),
        "role": role,
    }

    if role == UserRole.SUPPLIER.value:
        sanitized["supplier_profile"] = {
            "company_name": data["supplier_profile"]["company_name"].strip(),
            "tax_id": data["supplier_profile"]["tax_id"].strip(),
        }

    return sanitized


def validate_login_payload(data: Any) -> Dict[str, str]:
    """Validate user login credentials."""
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object")

    details: Dict[str, str] = {}
    email = data.get("email")
    password = data.get("password")

    if not email or not isinstance(email, str) or not EMAIL_REGEX.match(email.strip()):
        details["email"] = "A valid email address is required."

    if not password or not isinstance(password, str):
        details["password"] = "Password is required."

    if details:
        first_error = next(iter(details.values()))
        raise ValidationError(message=first_error, details=details)

    return {
        "email": email.strip().lower(),
        "password": password,
    }
