"""Checkout and order processing service with pessimistic concurrency control."""

import traceback
from typing import Any, Dict, List

from app.extensions import db
from app.middleware.error_handler import AppException
from app.models.cart_item_model import CartItemModel
from app.models.cart_model import CartModel
from app.models.order_item_model import OrderItemModel
from app.models.order_model import OrderModel
from app.models.payment_model import PaymentModel
from app.models.product_model import ProductModel
from app.models.user_model import UserModel
from app.services.audit_service import AuditService
from app.services.payment_service import mock_payment_service
from app.services.pricing_service import PricingService
from app.utils.constants import ErrorCode, OrderStatus, PaymentStatus, UserRole


class CheckoutService:
    """Service orchestrating transactional checkout, row locks, price validation, and orders."""

    @classmethod
    def execute_checkout(
        cls,
        customer_id: int,
        expected_total_paise: int,
        payment_method: str = "card",
        mock_payment_status: str = "success",
    ) -> OrderModel:
        """Execute checkout inside a pessimistic row-locked ACID transaction.

        Flow:
        1. Fetch customer's cart items.
        2. Acquire row locks on products (SELECT ... FOR UPDATE) in canonical ID order.
        3. Enforce stock availability and active status.
        4. Re-price all items from DB products.
        5. Compare fresh total against expected_total_paise; raise 409 price_changed on mismatch.
        6. Atomically decrement inventory, snapshot prices in order_items, create order.
        7. Invoke MockPaymentService. If failed, rollback and raise 402 payment_failed.
        8. On payment success, persist payment record, set order to 'paid', empty cart, commit.
        """
        cart = db.session.query(CartModel).filter_by(customer_id=customer_id).first()
        if not cart:
            raise AppException(
                message="Shopping cart not found.",
                code=ErrorCode.BAD_REQUEST.value,
                status_code=400,
            )

        cart_items: List[CartItemModel] = (
            db.session.query(CartItemModel)
            .filter_by(cart_id=cart.id)
            .order_by(CartItemModel.product_id.asc())
            .all()
        )

        if not cart_items:
            raise AppException(
                message="Shopping cart is empty. Please add items before checkout.",
                code=ErrorCode.BAD_REQUEST.value,
                status_code=400,
            )

        # Canonical lock ordering by product_id ASC to prevent deadlocks across concurrent checkouts
        sorted_product_ids = sorted({item.product_id for item in cart_items})

        # Lock product rows with pessimistic concurrency control
        locked_products = (
            db.session.query(ProductModel)
            .filter(ProductModel.id.in_(sorted_product_ids))
            .with_for_update()
            .order_by(ProductModel.id.asc())
            .all()
        )

        product_map: Dict[int, ProductModel] = {p.id: p for p in locked_products}

        # 1. Availability and Stock Verification
        for item in cart_items:
            product = product_map.get(item.product_id)
            if not product or not product.is_active or product.is_deleted:
                db.session.rollback()
                raise AppException(
                    message=f"Product with ID {item.product_id} is no longer available.",
                    code=ErrorCode.BAD_REQUEST.value,
                    status_code=400,
                )

            if item.quantity > product.stock_quantity:
                db.session.rollback()
                AuditService.log_error(
                    endpoint="/api/v1/orders/checkout",
                    method="POST",
                    status_code=422,
                    error_code=ErrorCode.INSUFFICIENT_STOCK.value,
                    error_message="One or more items in your cart do not have sufficient stock.",
                    user_id=customer_id,
                )
                raise AppException(
                    message="One or more items in your cart do not have sufficient stock.",
                    code=ErrorCode.INSUFFICIENT_STOCK.value,
                    status_code=422,
                    details={
                        "product_id": product.id,
                        "requested_quantity": item.quantity,
                        "available_stock": product.stock_quantity,
                    },
                )

        # 2. Server-side Re-pricing from locked product rows
        fresh_total_paise = 0
        changed_items: List[Dict[str, Any]] = []

        for item in cart_items:
            product = product_map[item.product_id]
            line_total = PricingService.calculate_line_total(
                product.unit_price_paise, item.quantity
            )
            fresh_total_paise += line_total

        # 3. Price Guard: Check against client's expected total
        if fresh_total_paise != expected_total_paise:
            # Collect changed items for client resolution
            for item in cart_items:
                product = product_map[item.product_id]
                changed_items.append(
                    {
                        "product_id": product.id,
                        "current_unit_price_paise": product.unit_price_paise,
                    }
                )

            db.session.rollback()
            AuditService.log_error(
                endpoint="/api/v1/orders/checkout",
                method="POST",
                status_code=409,
                error_code=ErrorCode.PRICE_CHANGED.value,
                error_message="Item prices have changed since you loaded your cart.",
                user_id=customer_id,
            )
            raise AppException(
                message="Item prices have changed since you loaded your cart. Please review your updated total before proceeding.",
                code=ErrorCode.PRICE_CHANGED.value,
                status_code=409,
                details={
                    "expected_total_paise": expected_total_paise,
                    "new_total_paise": fresh_total_paise,
                    "changed_items": changed_items,
                },
            )

        try:
            # 4. Atomic inventory deduction
            for item in cart_items:
                rows_updated = (
                    db.session.query(ProductModel)
                    .filter(
                        ProductModel.id == item.product_id,
                        ProductModel.stock_quantity >= item.quantity,
                        ProductModel.is_active.is_(True),
                        ProductModel.is_deleted.is_(False),
                    )
                    .update(
                        {ProductModel.stock_quantity: ProductModel.stock_quantity - item.quantity},
                        synchronize_session=False,
                    )
                )
                if rows_updated == 0:
                    db.session.rollback()
                    AuditService.log_error(
                        endpoint="/api/v1/orders/checkout",
                        method="POST",
                        status_code=422,
                        error_code=ErrorCode.INSUFFICIENT_STOCK.value,
                        error_message="Atomic stock deduction failed due to insufficient stock.",
                        user_id=customer_id,
                    )
                    raise AppException(
                        message="One or more items in your cart do not have sufficient stock.",
                        code=ErrorCode.INSUFFICIENT_STOCK.value,
                        status_code=422,
                        details={
                            "product_id": item.product_id,
                            "requested_quantity": item.quantity,
                        },
                    )

            # 5. Order entity creation
            order = OrderModel(
                customer_id=customer_id,
                status=OrderStatus.PENDING.value,
                total_amount_paise=fresh_total_paise,
            )
            db.session.add(order)
            db.session.flush()  # Populates order.id

            # 6. Immutable Order Items price snapshots
            for item in cart_items:
                product = product_map[item.product_id]
                line_total = PricingService.calculate_line_total(
                    product.unit_price_paise, item.quantity
                )
                order_item = OrderItemModel(
                    order_id=order.id,
                    product_id=product.id,
                    quantity=item.quantity,
                    unit_price_paise=product.unit_price_paise,
                    line_total_paise=line_total,
                )
                db.session.add(order_item)

            # 7. Mock Payment Gateway invocation
            payment_res = mock_payment_service.process_payment(
                order_id=order.id,
                amount_paise=fresh_total_paise,
                payment_method=payment_method,
                mock_status=mock_payment_status,
            )

            if not payment_res.success:
                db.session.rollback()
                AuditService.log_error(
                    endpoint="/api/v1/orders/checkout",
                    method="POST",
                    status_code=402,
                    error_code=ErrorCode.PAYMENT_FAILED.value,
                    error_message="Payment authorization declined by simulated gateway.",
                    user_id=customer_id,
                )
                raise AppException(
                    message="Payment authorization failed. The transaction was rolled back.",
                    code=ErrorCode.PAYMENT_FAILED.value,
                    status_code=402,
                )

            # 8. Payment record persistence and order status update
            payment_record = PaymentModel(
                order_id=order.id,
                transaction_reference=payment_res.transaction_reference,
                provider=payment_res.provider,
                status=PaymentStatus.SUCCESS.value,
                amount_paise=fresh_total_paise,
                payment_method=payment_method,
                gateway_response=payment_res.gateway_response,
            )
            db.session.add(payment_record)
            order.status = OrderStatus.PAID.value

            # 9. Clear customer's shopping cart
            db.session.query(CartItemModel).filter_by(cart_id=cart.id).delete()

            # 10. Commit transaction
            db.session.commit()
            return order

        except AppException:
            db.session.rollback()
            raise
        except Exception as e:
            db.session.rollback()
            AuditService.log_error(
                endpoint="/api/v1/orders/checkout",
                method="POST",
                status_code=500,
                error_code=ErrorCode.INTERNAL_SERVER_ERROR.value,
                error_message=str(e),
                stack_trace=traceback.format_exc(),
                user_id=customer_id,
            )
            raise AppException(
                message=f"An unexpected error occurred during checkout: {str(e)}",
                code=ErrorCode.INTERNAL_SERVER_ERROR.value,
                status_code=500,
            )

    @classmethod
    def list_customer_orders(cls, customer_id: int) -> List[OrderModel]:
        """List all orders belonging to the specified customer."""
        return (
            db.session.query(OrderModel)
            .filter_by(customer_id=customer_id)
            .order_by(OrderModel.created_at.desc())
            .all()
        )

    @classmethod
    def get_order_detail(cls, order_id: int, user: UserModel) -> OrderModel:
        """Retrieve order details with snapshotted items. Enforce ownership unless admin."""
        order = db.session.query(OrderModel).filter_by(id=order_id).first()
        if not order:
            raise AppException(
                message="Order not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        if user.role != UserRole.ADMIN.value and order.customer_id != user.id:
            raise AppException(
                message="Access denied to requested order.",
                code=ErrorCode.FORBIDDEN.value,
                status_code=403,
            )

        return order
