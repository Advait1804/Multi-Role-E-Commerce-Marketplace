"""Unit tests for SQLAlchemy models and utilities."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.audit_log_model import AuditLogModel
from app.models.cart_item_model import CartItemModel
from app.models.cart_model import CartModel
from app.models.category_model import CategoryModel
from app.models.error_log_model import ErrorLogModel
from app.models.order_item_model import OrderItemModel
from app.models.order_model import OrderModel
from app.models.payment_model import PaymentModel
from app.models.price_history_model import PriceHistoryModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.utils.constants import OrderStatus, PaymentStatus, SupplierStatus, UserRole
from app.utils.currency import calculate_line_total_paise, paise_to_rupees_str, rupees_to_paise


def test_currency_calculations():
    """Verify monetary calculations strictly use integer paise."""
    # 1 unit @ Rs 200 (20000 paise) * 5 = 100000 paise (Rs 1000)
    line_total = calculate_line_total_paise(20000, 5)
    assert line_total == 100000
    assert paise_to_rupees_str(100000) == "₹1,000.00"
    assert rupees_to_paise(200.0) == 20000

    with pytest.raises(ValueError):
        calculate_line_total_paise(-100, 2)


def test_create_user_and_supplier_profile(app):
    """Test user creation and supplier profile association."""
    with app.app_context():
        user = UserModel(
            email="supplier1@example.com",
            password_hash="hashed_pw_dummy",
            full_name="Supplier One",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add(user)
        db.session.commit()

        profile = SupplierProfileModel(
            user_id=user.id,
            company_name="Acme Tech",
            tax_id="GST-12345",
            status=SupplierStatus.PENDING.value,
        )
        db.session.add(profile)
        db.session.commit()

        assert profile.id is not None
        assert profile.status == "pending"
        assert profile.user.email == "supplier1@example.com"


def test_create_category_and_product(app):
    """Test category creation and supplier product listing in integer paise."""
    with app.app_context():
        # Setup supplier
        user = UserModel(
            email="sup2@example.com",
            password_hash="hash",
            full_name="Sup Two",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add(user)
        db.session.commit()

        supplier = SupplierProfileModel(
            user_id=user.id,
            company_name="Apex Micro",
            tax_id="TAX-999",
            status=SupplierStatus.APPROVED.value,
        )
        db.session.add(supplier)

        # Setup category
        category = CategoryModel(
            name="Microcontrollers",
            slug="microcontrollers",
            description="Dev boards",
        )
        db.session.add(category)
        db.session.commit()

        # Setup product
        product = ProductModel(
            supplier_id=supplier.id,
            category_id=category.id,
            title="ESP32 DevKit",
            unit_price_paise=45000,  # Rs 450.00
            stock_quantity=50,
            is_active=True,
            is_deleted=False,
        )
        db.session.add(product)
        db.session.commit()

        assert product.id is not None
        assert product.unit_price_paise == 45000
        assert product.is_deleted is False


def test_price_history_recording(app):
    """Test price history log creation."""
    with app.app_context():
        user = UserModel(
            email="admin@example.com",
            password_hash="h",
            full_name="Admin",
            role=UserRole.ADMIN.value,
        )
        db.session.add(user)
        db.session.commit()

        supplier = SupplierProfileModel(user_id=user.id, company_name="Co", tax_id="T1")
        category = CategoryModel(name="Cat", slug="cat-1")
        db.session.add_all([supplier, category])
        db.session.commit()

        product = ProductModel(
            supplier_id=supplier.id,
            category_id=category.id,
            title="Sensor",
            unit_price_paise=20000,
            stock_quantity=10,
        )
        db.session.add(product)
        db.session.commit()

        history = PriceHistoryModel(
            product_id=product.id,
            old_price_paise=20000,
            new_price_paise=35000,
            changed_by=user.id,
        )
        db.session.add(history)
        db.session.commit()

        assert history.id is not None
        assert history.old_price_paise == 20000
        assert history.new_price_paise == 35000


def test_cart_and_cart_items_unique_constraint(app):
    """Test cart creation and unique constraint on (cart_id, product_id)."""
    with app.app_context():
        customer = UserModel(
            email="cust@example.com",
            password_hash="h",
            full_name="Cust",
            role=UserRole.CUSTOMER.value,
        )
        supplier_user = UserModel(
            email="sup3@example.com",
            password_hash="h",
            full_name="Sup",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add_all([customer, supplier_user])
        db.session.commit()

        supplier = SupplierProfileModel(user_id=supplier_user.id, company_name="Co", tax_id="T2")
        category = CategoryModel(name="Cat2", slug="cat-2")
        db.session.add_all([supplier, category])
        db.session.commit()

        product = ProductModel(
            supplier_id=supplier.id, category_id=category.id, title="Item", unit_price_paise=1000
        )
        cart = CartModel(customer_id=customer.id)
        db.session.add_all([product, cart])
        db.session.commit()

        item1 = CartItemModel(cart_id=cart.id, product_id=product.id, quantity=2)
        db.session.add(item1)
        db.session.commit()

        # Adding same product to same cart should raise IntegrityError
        item2 = CartItemModel(cart_id=cart.id, product_id=product.id, quantity=1)
        db.session.add(item2)
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_order_and_snapshotted_order_items(app):
    """Test order and immutable price snapshot in order_items."""
    with app.app_context():
        customer = UserModel(
            email="cust2@example.com",
            password_hash="h",
            full_name="Cust2",
            role=UserRole.CUSTOMER.value,
        )
        supplier_user = UserModel(
            email="sup4@example.com",
            password_hash="h",
            full_name="Sup4",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add_all([customer, supplier_user])
        db.session.commit()

        supplier = SupplierProfileModel(user_id=supplier_user.id, company_name="Co", tax_id="T3")
        category = CategoryModel(name="Cat3", slug="cat-3")
        db.session.add_all([supplier, category])
        db.session.commit()

        product = ProductModel(
            supplier_id=supplier.id, category_id=category.id, title="Widget", unit_price_paise=15000
        )
        db.session.add(product)
        db.session.commit()

        order = OrderModel(
            customer_id=customer.id,
            status=OrderStatus.PAID.value,
            total_amount_paise=30000,
        )
        db.session.add(order)
        db.session.commit()

        order_item = OrderItemModel(
            order_id=order.id,
            product_id=product.id,
            quantity=2,
            unit_price_paise=15000,
            line_total_paise=30000,
        )
        payment = PaymentModel(
            order_id=order.id,
            transaction_reference="TX-TEST-001",
            provider="mock_gateway",
            status=PaymentStatus.SUCCESS.value,
            amount_paise=30000,
            payment_method="card",
        )
        db.session.add_all([order_item, payment])
        db.session.commit()

        assert order.items[0].line_total_paise == 30000
        assert order.payment.status == "success"


def test_audit_logs_and_error_logs(app):
    """Test audit log and runtime error log creation."""
    with app.app_context():
        audit = AuditLogModel(
            user_id=None,
            action="price_update",
            entity_type="product",
            entity_id=101,
            needs_review=True,
            metadata_json={"old": 1000, "new": 2000, "percent": 100.0},
        )
        error = ErrorLogModel(
            request_id="REQ-TEST-123",
            endpoint="/api/v1/orders/checkout",
            method="POST",
            status_code=500,
            error_code="internal_server_error",
            error_message="Simulated test crash",
            stack_trace="Traceback...",
        )
        db.session.add_all([audit, error])
        db.session.commit()

        assert audit.id is not None
        assert audit.needs_review is True
        assert error.id is not None
        assert error.request_id == "REQ-TEST-123"
