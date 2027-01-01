"""Orders and Checkout controller."""

from flask import Blueprint, g, request

from app.middleware.role_guard import role_required
from app.services.checkout_service import CheckoutService
from app.utils.cart_validators import validate_checkout_payload
from app.views.order_view import OrderView

checkout_bp = Blueprint("orders", __name__)


@checkout_bp.route("/checkout", methods=["POST"])
@role_required("customer")
def checkout():
    """Execute order checkout with pessimistic concurrency protection."""
    payload = request.get_json(silent=True) or {}
    validated = validate_checkout_payload(payload)

    order = CheckoutService.execute_checkout(
        customer_id=g.current_user.id,
        expected_total_paise=validated["expected_total_paise"],
        payment_method=validated["payment_method"],
        mock_payment_status=validated["mock_payment_status"],
    )
    return OrderView.render_checkout_success(order)


@checkout_bp.route("", methods=["GET"])
@role_required("customer")
def list_orders():
    """List authenticated customer's past orders."""
    orders = CheckoutService.list_customer_orders(customer_id=g.current_user.id)
    return OrderView.render_order_list(orders)


@checkout_bp.route("/<int:order_id>", methods=["GET"])
@role_required("customer", "admin")
def get_order(order_id: int):
    """Retrieve details of a specific order including snapshotted prices."""
    order = CheckoutService.get_order_detail(order_id=order_id, user=g.current_user)
    return OrderView.render_order_detail(order)
