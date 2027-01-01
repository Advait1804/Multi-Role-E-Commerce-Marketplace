"""Integration tests for Checkout and Orders endpoints (/api/v1/orders)."""

from app.extensions import db
from app.models.category_model import CategoryModel
from app.models.order_model import OrderModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.services.auth_service import AuthService
from app.utils.constants import SupplierStatus, UserRole


def _setup_store(app):
    """Setup supplier, category, product, and customer."""
    with app.app_context():
        sup_user = UserModel(
            email="sup_chk@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Checkout Supplier",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add(sup_user)
        db.session.flush()

        sup_prof = SupplierProfileModel(
            user_id=sup_user.id,
            company_name="Checkout Electronics",
            tax_id="GSTCHK999",
            status=SupplierStatus.APPROVED.value,
        )
        db.session.add(sup_prof)
        db.session.flush()

        cat = CategoryModel(name="ICs", slug="ics-checkout")
        db.session.add(cat)
        db.session.flush()

        prod = ProductModel(
            supplier_id=sup_prof.id,
            category_id=cat.id,
            title="Microcontroller STM32",
            description="32-bit MCU",
            unit_price_paise=30000,  # Rs 300
            stock_quantity=10,
            is_active=True,
            is_deleted=False,
        )
        db.session.add(prod)

        cust = UserModel(
            email="cust_chk@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Checkout Customer",
            role=UserRole.CUSTOMER.value,
        )
        db.session.add(cust)
        db.session.commit()

        return cust.id, prod.id


def _get_customer_token(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "cust_chk@example.com", "password": "Password123!"},
    )
    return res.get_json()["data"]["access_token"]


def test_successful_checkout_flow(client, app):
    """Verify complete successful checkout flow with stock decrement and cart clearing."""
    cust_id, prod_id = _setup_store(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Add 2 units of product (30,000 paise each -> 60,000 paise)
    add_res = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 2},
    )
    assert add_res.status_code == 200

    # 2. Execute checkout with matching expected total (60,000 paise)
    checkout_res = client.post(
        "/api/v1/orders/checkout",
        headers=headers,
        json={
            "expected_total_paise": 60000,
            "payment_method": "card",
            "mock_payment_status": "success",
        },
    )
    assert checkout_res.status_code == 201
    order_data = checkout_res.get_json()["data"]

    assert order_data["status"] == "paid"
    assert order_data["total_amount_paise"] == 60000
    assert order_data["transaction_reference"].startswith("TX-MOCK-")
    assert len(order_data["items"]) == 1
    assert order_data["items"][0]["product_id"] == prod_id
    assert order_data["items"][0]["quantity"] == 2
    assert order_data["items"][0]["unit_price_paise"] == 30000
    assert order_data["items"][0]["line_total_paise"] == 60000

    order_id = order_data["order_id"]

    # 3. Verify stock was decremented from 10 to 8
    with app.app_context():
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        assert p.stock_quantity == 8

    # 4. Verify cart is now empty
    cart_res = client.get("/api/v1/cart", headers=headers)
    assert cart_res.status_code == 200
    assert cart_res.get_json()["data"]["total_item_count"] == 0

    # 5. Fetch order detail endpoint
    detail_res = client.get(f"/api/v1/orders/{order_id}", headers=headers)
    assert detail_res.status_code == 200
    detail_data = detail_res.get_json()["data"]
    assert detail_data["order_id"] == order_id
    assert detail_data["payment"]["status"] == "success"


def test_checkout_price_changed_guard_rejects_and_rolls_back(client, app):
    """Verify that when product price changes, checkout aborts with 409 price_changed."""
    cust_id, prod_id = _setup_store(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Customer adds 2 units @ 30,000 paise = 60,000 paise
    client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 2},
    )

    # Supplier changes price in database from 30,000 to 35,000 paise
    with app.app_context():
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        p.unit_price_paise = 35000
        db.session.commit()

    # Customer submits checkout expecting old price (60,000 paise)
    res = client.post(
        "/api/v1/orders/checkout",
        headers=headers,
        json={"expected_total_paise": 60000},
    )
    assert res.status_code == 409
    err = res.get_json()["error"]
    assert err["code"] == "price_changed"
    assert err["details"]["expected_total_paise"] == 60000
    assert err["details"]["new_total_paise"] == 70000  # 2 * 35000

    # Verify no order was created
    with app.app_context():
        orders_count = db.session.query(OrderModel).filter_by(customer_id=cust_id).count()
        assert orders_count == 0

        # Stock remained untouched at 10
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        assert p.stock_quantity == 10

    # Verify cart still has the items
    cart_res = client.get("/api/v1/cart", headers=headers)
    assert cart_res.get_json()["data"]["total_item_count"] == 2


def test_checkout_rejects_insufficient_stock(client, app):
    """Verify that checkout aborts if stock drops below requested quantity."""
    cust_id, prod_id = _setup_store(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Add 5 units
    client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 5},
    )

    # Supplier reduces stock to 3 units
    with app.app_context():
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        p.stock_quantity = 3
        db.session.commit()

    # Attempt checkout
    res = client.post(
        "/api/v1/orders/checkout",
        headers=headers,
        json={"expected_total_paise": 150000},
    )
    assert res.status_code == 422
    err = res.get_json()["error"]
    assert err["code"] == "insufficient_stock"
    assert err["details"]["available_stock"] == 3
    assert err["details"]["requested_quantity"] == 5


def test_checkout_rolls_back_on_payment_failure(client, app):
    """Verify that failed mock payment rolls back transaction without creating order."""
    cust_id, prod_id = _setup_store(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 1},
    )

    res = client.post(
        "/api/v1/orders/checkout",
        headers=headers,
        json={
            "expected_total_paise": 30000,
            "mock_payment_status": "failed",
        },
    )
    assert res.status_code == 402
    assert res.get_json()["error"]["code"] == "payment_failed"

    # Verify no order created and stock remains 10
    with app.app_context():
        assert db.session.query(OrderModel).filter_by(customer_id=cust_id).count() == 0
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        assert p.stock_quantity == 10


def test_placed_order_retains_price_snapshot_after_future_supplier_edits(client, app):
    """Verify that orders retain snapshotted price even if supplier modifies product price later."""
    cust_id, prod_id = _setup_store(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 1},
    )
    checkout_res = client.post(
        "/api/v1/orders/checkout",
        headers=headers,
        json={"expected_total_paise": 30000},
    )
    order_id = checkout_res.get_json()["data"]["order_id"]

    # Supplier changes price from 30,000 to 99,000 paise
    with app.app_context():
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        p.unit_price_paise = 99000
        db.session.commit()

    # Order details still reflect 30,000 paise
    order_res = client.get(f"/api/v1/orders/{order_id}", headers=headers)
    assert order_res.status_code == 200
    order_data = order_res.get_json()["data"]
    assert order_data["total_amount_paise"] == 30000
    assert order_data["items"][0]["unit_price_paise"] == 30000
