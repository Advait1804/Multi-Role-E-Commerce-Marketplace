"""Pricing service - single source of truth for monetary calculations in integer paise.

All prices and line totals are strictly stored and computed as integer paise.
Zero floating-point arithmetic is permitted for monetary calculations.
Client-sent prices are strictly ignored across all operations.
"""

from typing import Any, Dict, List, Sequence, Tuple

from app.models.product_model import ProductModel


class PricingService:
    """Authoritative service for monetary arithmetic and cart pricing calculations."""

    @staticmethod
    def calculate_line_total(unit_price_paise: int, quantity: int) -> int:
        """Calculate line total in integer paise.

        Formula: line_total = unit_price * quantity
        Example: 1 unit at Rs 200 (20,000 paise) * 5 units = 100,000 paise (Rs 1,000).

        :param unit_price_paise: Authoritative unit price in paise (>= 0).
        :param quantity: Quantity of items (>= 0).
        :return: Total in integer paise.
        :raises ValueError: If unit_price_paise or quantity is negative or not an int.
        """
        if not isinstance(unit_price_paise, int) or unit_price_paise < 0:
            raise ValueError(f"unit_price_paise must be a non-negative integer, got {unit_price_paise}")
        if not isinstance(quantity, int) or quantity < 0:
            raise ValueError(f"quantity must be a non-negative integer, got {quantity}")

        return int(unit_price_paise * quantity)

    @classmethod
    def calculate_cart_totals(
        cls, items: Sequence[Tuple[ProductModel, int]]
    ) -> Dict[str, Any]:
        """Aggregate cart line items and compute total amount in paise.

        Prices are strictly extracted from the ProductModel instances.
        Any client-specified price is ignored.

        :param items: Sequence of (ProductModel, quantity) tuples.
        :return: Dictionary containing formatted line items, total_amount_paise, and total_item_count.
        """
        calculated_items: List[Dict[str, Any]] = []
        total_amount_paise = 0
        total_item_count = 0

        for product, qty in items:
            unit_price = product.unit_price_paise
            line_total = cls.calculate_line_total(unit_price, qty)
            total_amount_paise += line_total
            total_item_count += qty

            is_available = (
                product.is_active
                and not product.is_deleted
                and (product.stock_quantity >= qty)
            )

            calculated_items.append(
                {
                    "product_id": product.id,
                    "title": product.title,
                    "image_url": product.image_url,
                    "quantity": qty,
                    "unit_price_paise": unit_price,
                    "line_total_paise": line_total,
                    "available_stock": product.stock_quantity,
                    "is_available": is_available,
                }
            )

        return {
            "items": calculated_items,
            "total_amount_paise": total_amount_paise,
            "total_item_count": total_item_count,
        }
