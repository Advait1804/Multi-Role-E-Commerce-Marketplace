"""Order and checkout serialization views conforming to CONVENTIONS.md."""

from typing import List

from flask import jsonify

from app.models.order_model import OrderModel


class OrderView:
    """View rendering order serialization envelopes."""

    @staticmethod
    def render_checkout_success(order: OrderModel, status_code: int = 201):
        """Render 201 Created response after successful checkout and payment."""
        items_payload = [
            {
                "product_id": item.product_id,
                "title": item.product.title if item.product else "",
                "quantity": item.quantity,
                "unit_price_paise": item.unit_price_paise,
                "line_total_paise": item.line_total_paise,
            }
            for item in order.items
        ]

        tx_ref = order.payment.transaction_reference if order.payment else None

        return jsonify(
            {
                "success": True,
                "data": {
                    "order_id": order.id,
                    "status": order.status,
                    "total_amount_paise": order.total_amount_paise,
                    "transaction_reference": tx_ref,
                    "items": items_payload,
                    "created_at": order.created_at.isoformat(),
                },
                "message": "Order created and paid successfully.",
            }
        ), status_code

    @staticmethod
    def render_order_list(orders: List[OrderModel], status_code: int = 200):
        """Render customer orders history."""
        orders_payload = [
            {
                "order_id": order.id,
                "status": order.status,
                "total_amount_paise": order.total_amount_paise,
                "item_count": sum(item.quantity for item in order.items),
                "created_at": order.created_at.isoformat(),
            }
            for order in orders
        ]
        return jsonify({"success": True, "data": orders_payload}), status_code

    @staticmethod
    def render_order_detail(order: OrderModel, status_code: int = 200):
        """Render full order detail with snapshotted items and payment information."""
        items_payload = [
            {
                "product_id": item.product_id,
                "title": item.product.title if item.product else "",
                "quantity": item.quantity,
                "unit_price_paise": item.unit_price_paise,
                "line_total_paise": item.line_total_paise,
            }
            for item in order.items
        ]

        payment_payload = None
        if order.payment:
            payment_payload = {
                "status": order.payment.status,
                "provider": order.payment.provider,
                "transaction_reference": order.payment.transaction_reference,
            }

        return jsonify(
            {
                "success": True,
                "data": {
                    "order_id": order.id,
                    "status": order.status,
                    "total_amount_paise": order.total_amount_paise,
                    "payment": payment_payload,
                    "items": items_payload,
                    "created_at": order.created_at.isoformat(),
                },
            }
        ), status_code
