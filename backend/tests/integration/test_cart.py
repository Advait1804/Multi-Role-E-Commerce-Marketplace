"""Integration tests for Customer Cart Management endpoints (/api/v1/cart)."""

from app.extensions import db
from app.models.category_model import CategoryModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.services.auth_service import AuthService
from app.utils.constants import SupplierStatus, UserRole


def _setup_customer_and_product(app):
    """Helper fixture to create an approved supplier with a product, and a customer."""
    with app.app_context():
        # Create approved supplier
        sup_user = UserModel(
            email="sup_cart@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Cart Supplier",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add(sup_user)
        db.session.flush()

        sup_prof = SupplierProfileModel(
            user_id=sup_user.id,
            company_name="Cart Electronics",
            tax_id="GST12345",
            status=SupplierStatus.APPROVED.value,
        )
        db.session.add(sup_prof)
        db.session.flush()

        # Category and Product
        cat = CategoryModel(name="Dev Boards", slug="dev-boards-cart")
        db.session.add(cat)
        db.session.flush()

        prod = ProductModel(
            supplier_id=sup_prof.id,
            category_id=cat.id,
            title="ESP32 Cart Test",
            description="Testing Cart",
            unit_price_paise=20000,  # Rs 200
            stock_quantity=10,
            is_active=True,
            is_deleted=False,
        )
        db.session.add(prod)

        # Customer
        cust_user = UserModel(
            email="cust_cart@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Cart Customer",
            role=UserRole.CUSTOMER.value,
        )
        db.session.add(cust_user)
        db.session.commit()

        prod_id = prod.id
        cust_id = cust_user.id
        sup_user_id = sup_user.id

    return cust_id, prod_id, sup_user_id


def _get_customer_token(client):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "cust_cart@example.com", "password": "Password123!"},
    )
    return res.get_json()["data"]["access_token"]


def test_add_item_and_ignore_client_sent_price(client, app):
    """Verify item addition and that client-sent price is strictly ignored."""
    cust_id, prod_id, _ = _setup_customer_and_product(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Attempt to pass a fraudulent client-sent unit price of 10 paise instead of 20000 paise
    payload = {
        "product_id": prod_id,
        "quantity": 2,
        "unit_price_paise": 10,
    }
    res = client.post("/api/v1/cart/items", headers=headers, json=payload)
    assert res.status_code == 200
    data = res.get_json()["data"]

    # Price must strictly be 20000 paise, line total must be 40000 paise
    assert data["product_id"] == prod_id
    assert data["quantity"] == 2
    assert data["unit_price_paise"] == 20000
    assert data["line_total_paise"] == 40000


def test_cart_totals_and_dynamic_recalculation_after_price_edit(client, app):
    """Verify that cart dynamically re-prices when supplier updates product price (BR-03)."""
    cust_id, prod_id, _ = _setup_customer_and_product(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Add 5 units at Rs 200 (20000 paise each) -> Rs 1000 (100000 paise)
    res = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 5},
    )
    assert res.status_code == 200

    # Fetch cart
    cart_res = client.get("/api/v1/cart", headers=headers)
    assert cart_res.status_code == 200
    cart_data = cart_res.get_json()["data"]
    assert cart_data["total_amount_paise"] == 100000
    assert cart_data["total_item_count"] == 5

    # Supplier changes price from 20000 to 25000 paise
    with app.app_context():
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        p.unit_price_paise = 25000
        db.session.commit()

    # Re-fetch cart: total must immediately update to 5 * 25000 = 125000 paise
    re_cart_res = client.get("/api/v1/cart", headers=headers)
    assert re_cart_res.status_code == 200
    re_cart_data = re_cart_res.get_json()["data"]
    assert re_cart_data["total_amount_paise"] == 125000
    assert re_cart_data["items"][0]["unit_price_paise"] == 25000
    assert re_cart_data["items"][0]["line_total_paise"] == 125000


def test_cart_quantity_stock_validation(client, app):
    """Verify stock constraints: cannot add or update quantity above available inventory."""
    cust_id, prod_id, _ = _setup_customer_and_product(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Stock is 10; attempt to add 11
    res = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 11},
    )
    assert res.status_code == 422
    err = res.get_json()["error"]
    assert err["code"] == "insufficient_stock"
    assert err["details"]["available_stock"] == 10

    # Add 8 (succeeds)
    ok_res = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 8},
    )
    assert ok_res.status_code == 200

    # Attempt to update to 12 (fails)
    update_fail = client.put(
        f"/api/v1/cart/items/{prod_id}",
        headers=headers,
        json={"quantity": 12},
    )
    assert update_fail.status_code == 422
    assert update_fail.get_json()["error"]["code"] == "insufficient_stock"

    # Attempt quantity < 1 (fails validation)
    zero_qty = client.put(
        f"/api/v1/cart/items/{prod_id}",
        headers=headers,
        json={"quantity": 0},
    )
    assert zero_qty.status_code == 400
    assert zero_qty.get_json()["error"]["code"] == "validation_error"


def test_cart_remove_item_and_clear(client, app):
    """Verify removing individual items and clearing the cart."""
    cust_id, prod_id, _ = _setup_customer_and_product(app)
    token = _get_customer_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 3},
    )

    # Remove item
    del_res = client.delete(f"/api/v1/cart/items/{prod_id}", headers=headers)
    assert del_res.status_code == 200

    # Cart should now be empty
    cart_res = client.get("/api/v1/cart", headers=headers)
    assert cart_res.status_code == 200
    assert cart_res.get_json()["data"]["total_item_count"] == 0
    assert len(cart_res.get_json()["data"]["items"]) == 0

    # Add again and test clear_cart
    client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"product_id": prod_id, "quantity": 2},
    )
    clear_res = client.delete("/api/v1/cart", headers=headers)
    assert clear_res.status_code == 200

    cart_empty = client.get("/api/v1/cart", headers=headers)
    assert cart_empty.get_json()["data"]["total_item_count"] == 0
