"""Cart business logic service."""

from typing import Any, Dict, List, Tuple

from app.extensions import db
from app.middleware.error_handler import AppException
from app.models.cart_item_model import CartItemModel
from app.models.cart_model import CartModel
from app.models.product_model import ProductModel
from app.services.pricing_service import PricingService
from app.utils.constants import ErrorCode, SupplierStatus


class CartService:
    """Service managing customer shopping cart operations and real-time pricing."""

    @classmethod
    def get_or_create_cart(cls, customer_id: int) -> CartModel:
        """Fetch existing cart or provision an empty cart for the customer."""
        cart = db.session.query(CartModel).filter_by(customer_id=customer_id).first()
        if not cart:
            cart = CartModel(customer_id=customer_id)
            db.session.add(cart)
            db.session.commit()
        return cart

    @classmethod
    def get_cart(cls, customer_id: int) -> Dict[str, Any]:
        """Retrieve customer's cart with real-time recalculation of all prices and totals."""
        cart = cls.get_or_create_cart(customer_id)

        # Eager load cart items and products
        cart_items = (
            db.session.query(CartItemModel)
            .filter_by(cart_id=cart.id)
            .order_by(CartItemModel.created_at.asc())
            .all()
        )

        item_pairs: List[Tuple[ProductModel, int]] = []
        for item in cart_items:
            product = db.session.query(ProductModel).filter_by(id=item.product_id).first()
            if product:
                item_pairs.append((product, item.quantity))

        return PricingService.calculate_cart_totals(item_pairs)

    @classmethod
    def add_item(cls, customer_id: int, product_id: int, quantity: int) -> Dict[str, Any]:
        """Add product to cart or increment quantity if already present.

        :param customer_id: Authenticated customer's user ID.
        :param product_id: Product identifier.
        :param quantity: Quantity to add (must be >= 1).
        :return: Line item dictionary with recalculation.
        """
        cart = cls.get_or_create_cart(customer_id)

        product = (
            db.session.query(ProductModel)
            .filter_by(id=product_id, is_deleted=False)
            .first()
        )
        if not product or not product.is_active:
            raise AppException(
                message="Product does not exist or is inactive.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        # Check supplier status
        if product.supplier and product.supplier.status != SupplierStatus.APPROVED.value:
            raise AppException(
                message="Product is not currently available for purchase.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        cart_item = (
            db.session.query(CartItemModel)
            .filter_by(cart_id=cart.id, product_id=product_id)
            .first()
        )

        target_quantity = (cart_item.quantity + quantity) if cart_item else quantity

        if target_quantity > product.stock_quantity:
            raise AppException(
                message="Requested quantity exceeds available stock.",
                code=ErrorCode.INSUFFICIENT_STOCK.value,
                status_code=422,
                details={
                    "product_id": product.id,
                    "requested_quantity": target_quantity,
                    "available_stock": product.stock_quantity,
                },
            )

        if cart_item:
            cart_item.quantity = target_quantity
        else:
            cart_item = CartItemModel(
                cart_id=cart.id,
                product_id=product_id,
                quantity=target_quantity,
            )
            db.session.add(cart_item)

        db.session.commit()

        line_total = PricingService.calculate_line_total(
            product.unit_price_paise, cart_item.quantity
        )
        return {
            "product_id": product.id,
            "quantity": cart_item.quantity,
            "unit_price_paise": product.unit_price_paise,
            "line_total_paise": line_total,
        }

    @classmethod
    def update_item_quantity(
        cls, customer_id: int, product_id: int, quantity: int
    ) -> Dict[str, Any]:
        """Update the quantity of a specific item in the cart.

        :param customer_id: Authenticated customer's user ID.
        :param product_id: Product identifier.
        :param quantity: Target quantity (must be >= 1).
        :return: Updated line item dictionary with recalculation.
        """
        cart = cls.get_or_create_cart(customer_id)

        cart_item = (
            db.session.query(CartItemModel)
            .filter_by(cart_id=cart.id, product_id=product_id)
            .first()
        )
        if not cart_item:
            raise AppException(
                message="Item not present in cart.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        product = (
            db.session.query(ProductModel)
            .filter_by(id=product_id, is_deleted=False)
            .first()
        )
        if not product or not product.is_active:
            raise AppException(
                message="Product is no longer available.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        if quantity > product.stock_quantity:
            raise AppException(
                message="Quantity exceeds current stock.",
                code=ErrorCode.INSUFFICIENT_STOCK.value,
                status_code=422,
                details={
                    "product_id": product.id,
                    "requested_quantity": quantity,
                    "available_stock": product.stock_quantity,
                },
            )

        cart_item.quantity = quantity
        db.session.commit()

        line_total = PricingService.calculate_line_total(
            product.unit_price_paise, cart_item.quantity
        )
        return {
            "product_id": product.id,
            "quantity": cart_item.quantity,
            "unit_price_paise": product.unit_price_paise,
            "line_total_paise": line_total,
        }

    @classmethod
    def remove_item(cls, customer_id: int, product_id: int) -> None:
        """Remove a line item from the customer's cart."""
        cart = cls.get_or_create_cart(customer_id)

        cart_item = (
            db.session.query(CartItemModel)
            .filter_by(cart_id=cart.id, product_id=product_id)
            .first()
        )
        if not cart_item:
            raise AppException(
                message="Item not present in cart.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        db.session.delete(cart_item)
        db.session.commit()

    @classmethod
    def clear_cart(cls, customer_id: int) -> None:
        """Empty all line items from the customer's cart."""
        cart = cls.get_or_create_cart(customer_id)
        db.session.query(CartItemModel).filter_by(cart_id=cart.id).delete()
        db.session.commit()
