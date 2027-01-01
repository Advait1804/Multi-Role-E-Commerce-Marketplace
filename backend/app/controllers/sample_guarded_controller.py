"""Sample guarded controller providing test routes for role authorization verification."""

from flask import Blueprint, jsonify

from app.middleware.error_handler import AppException
from app.middleware.role_guard import role_required

guarded_bp = Blueprint("guarded", __name__)


@guarded_bp.route("/test_price_changed_error", methods=["GET"])
def trigger_price_changed():
    """Endpoint for testing custom application exception handling."""
    raise AppException(
        message="Price changed during checkout",
        code="price_changed",
        status_code=409,
        details={"old_price": 2000, "new_price": 2500},
    )


@guarded_bp.route("/customer/dashboard", methods=["GET"])
@role_required("customer")
def customer_dashboard():
    """Customer-only protected endpoint."""
    return jsonify({"success": True, "data": {"message": "Welcome customer"}}), 200


@guarded_bp.route("/admin/users", methods=["GET"])
@role_required("admin")
def admin_manage_users():
    """Admin-only protected endpoint."""
    return jsonify({"success": True, "data": {"message": "Admin user list"}}), 200
