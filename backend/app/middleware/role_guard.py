"""Role-based access control (RBAC) decorators."""

from functools import wraps

from app.middleware.auth_middleware import get_current_user_from_request
from app.middleware.error_handler import build_error_response
from app.utils.constants import ErrorCode, SupplierStatus, UserRole


def login_required(fn):
    """Decorator ensuring request has a valid authenticated user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user_from_request()
        if not user:
            return build_error_response(
                code=ErrorCode.UNAUTHORIZED.value,
                message="Authentication required. Please provide a valid Bearer token.",
                status_code=401,
            )
        if not user.is_active:
            return build_error_response(
                code=ErrorCode.FORBIDDEN.value,
                message="Your account has been deactivated.",
                status_code=403,
            )
        return fn(*args, **kwargs)

    return wrapper


def role_required(*allowed_roles: str, require_approved_supplier: bool = True):
    """Decorator enforcing role restrictions and supplier approval status.

    Accepts one or more roles (e.g. @role_required('customer'), @role_required('supplier', 'admin')).
    If current user is a supplier, checks supplier_profile.status == 'approved'
    unless require_approved_supplier is explicitly False.
    """

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = get_current_user_from_request()
            if not user:
                return build_error_response(
                    code=ErrorCode.UNAUTHORIZED.value,
                    message="Authentication required. Please provide a valid Bearer token.",
                    status_code=401,
                )

            if not user.is_active:
                return build_error_response(
                    code=ErrorCode.FORBIDDEN.value,
                    message="Your account has been deactivated.",
                    status_code=403,
                )

            # Check role membership
            if user.role not in allowed_roles:
                return build_error_response(
                    code=ErrorCode.FORBIDDEN.value,
                    message=f"Access denied. Required role: {', '.join(allowed_roles)}.",
                    status_code=403,
                )

            # Invariant: Pending supplier cannot manage products / supplier-restricted actions
            if user.role == UserRole.SUPPLIER.value and require_approved_supplier:
                profile = user.supplier_profile
                status = profile.status if profile else SupplierStatus.PENDING.value
                if status != SupplierStatus.APPROVED.value:
                    error_code = (
                        ErrorCode.SUPPLIER_PENDING.value
                        if status == SupplierStatus.PENDING.value
                        else f"supplier_{status}"
                    )
                    return build_error_response(
                        code=error_code,
                        message=(
                            f"Supplier account is currently '{status}'. "
                            "Administrative approval is required to perform this action."
                        ),
                        status_code=403,
                        details={"supplier_status": status},
                    )

            return fn(*args, **kwargs)

        return wrapper

    return decorator
