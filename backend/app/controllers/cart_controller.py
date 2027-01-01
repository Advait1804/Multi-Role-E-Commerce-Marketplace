"""Cart controller handling customer shopping cart endpoints."""

from flask import Blueprint, g, request

from app.middleware.role_guard import role_required
from app.services.cart_service import CartService
from app.utils.cart_validators import (
    validate_add_to_cart_payload,
    validate_update_cart_quantity_payload,
)
from app.views.cart_view import CartView

cart_bp = Blueprint("cart", __name__)


@cart_bp.route("", methods=["GET"])
@role_required("customer")
def get_cart():
    """Retrieve the current customer's shopping cart with recalculated totals."""
    cart_data = CartService.get_cart(customer_id=g.current_user.id)
    return CartView.render_cart(cart_data)


@cart_bp.route("/items", methods=["POST"])
@role_required("customer")
def add_item_to_cart():
    """Add a product item to the shopping cart."""
    payload = request.get_json(silent=True) or {}
    validated = validate_add_to_cart_payload(payload)
    item_data = CartService.add_item(
        customer_id=g.current_user.id,
        product_id=validated["product_id"],
        quantity=validated["quantity"],
    )
    return CartView.render_item(item_data, message="Item added to cart.", status_code=200)


@cart_bp.route("/items/<int:product_id>", methods=["PUT"])
@role_required("customer")
def update_cart_item(product_id: int):
    """Update quantity for a product item in the shopping cart."""
    payload = request.get_json(silent=True) or {}
    quantity = validate_update_cart_quantity_payload(payload)
    item_data = CartService.update_item_quantity(
        customer_id=g.current_user.id,
        product_id=product_id,
        quantity=quantity,
    )
    return CartView.render_item(item_data, status_code=200)


@cart_bp.route("/items/<int:product_id>", methods=["DELETE"])
@role_required("customer")
def remove_cart_item(product_id: int):
    """Remove a product line item from the shopping cart."""
    CartService.remove_item(customer_id=g.current_user.id, product_id=product_id)
    return CartView.render_message("Item removed from cart.", status_code=200)


@cart_bp.route("", methods=["DELETE"])
@role_required("customer")
def clear_cart():
    """Clear all items from the customer's shopping cart."""
    CartService.clear_cart(customer_id=g.current_user.id)
    return CartView.render_message("Cart cleared successfully.", status_code=200)
