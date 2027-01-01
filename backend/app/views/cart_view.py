"""Cart serialization views adhering to CONVENTIONS.md standard envelope."""

from flask import jsonify


class CartView:
    """View rendering cart serialization payloads."""

    @staticmethod
    def render_cart(cart_data: dict, status_code: int = 200):
        """Render complete customer cart with recalculations."""
        return jsonify(
            {
                "success": True,
                "data": {
                    "items": cart_data.get("items", []),
                    "total_amount_paise": cart_data.get("total_amount_paise", 0),
                    "total_item_count": cart_data.get("total_item_count", 0),
                },
            }
        ), status_code

    @staticmethod
    def render_item(item_data: dict, message: str | None = None, status_code: int = 200):
        """Render single cart line item modification result."""
        payload = {
            "success": True,
            "data": {
                "product_id": item_data["product_id"],
                "quantity": item_data["quantity"],
                "unit_price_paise": item_data["unit_price_paise"],
                "line_total_paise": item_data["line_total_paise"],
            },
        }
        if message:
            payload["message"] = message
        return jsonify(payload), status_code

    @staticmethod
    def render_message(message: str, status_code: int = 200):
        """Render simple success message response."""
        return jsonify({"success": True, "message": message}), status_code
