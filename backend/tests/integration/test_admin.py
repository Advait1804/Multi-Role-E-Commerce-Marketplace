"""Integration tests for Admin Governance, Observability, and Auditing (/api/v1/admin)."""

from app.extensions import db
from app.models.audit_log_model import AuditLogModel
from app.models.category_model import CategoryModel
from app.models.order_model import OrderModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.services.auth_service import AuthService
from app.utils.constants import OrderStatus, SupplierStatus, UserRole


def _setup_admin_test_environment(app):
    """Seed test admin, supplier, customer, category, and product."""
    with app.app_context():
        # Admin
        admin = UserModel(
            email="superadmin@example.com",
            password_hash=AuthService.hash_password("AdminPass123!"),
            full_name="Super Admin",
            role=UserRole.ADMIN.value,
        )
        db.session.add(admin)

        # Pending Supplier
        supplier_user = UserModel(
            email="pending_sup@example.com",
            password_hash=AuthService.hash_password("SupPass123!"),
            full_name="Pending Supplier Rep",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add(supplier_user)
        db.session.flush()

        supplier_prof = SupplierProfileModel(
            user_id=supplier_user.id,
            company_name="Pending Tech Pvt Ltd",
            tax_id="GSTPENDING99",
            status=SupplierStatus.PENDING.value,
        )
        db.session.add(supplier_prof)

        # Customer
        customer = UserModel(
            email="customer_admin_test@example.com",
            password_hash=AuthService.hash_password("CustPass123!"),
            full_name="Test Customer",
            role=UserRole.CUSTOMER.value,
        )
        db.session.add(customer)
        db.session.flush()

        # Category and Product
        cat = CategoryModel(name="Sensors", slug="sensors-admin")
        db.session.add(cat)
        db.session.flush()

        product = ProductModel(
            supplier_id=supplier_prof.id,
            category_id=cat.id,
            title="Temperature Sensor I2C",
            description="Precision digital thermometer",
            unit_price_paise=15000,
            stock_quantity=3,  # Low stock (<= 5)
            is_active=True,
            is_deleted=False,
        )
        db.session.add(product)
        db.session.commit()

        return {
            "admin_id": admin.id,
            "supplier_prof_id": supplier_prof.id,
            "customer_id": customer.id,
            "product_id": product.id,
        }


def _get_token(client, email, password):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return res.get_json()["data"]["access_token"]


def test_admin_routes_forbidden_to_non_admins(client, app):
    """Verify non-admin roles (customer, supplier, unauthenticated) cannot access admin routes."""
    _setup_admin_test_environment(app)

    customer_tok = _get_token(client, "customer_admin_test@example.com", "CustPass123!")
    supplier_tok = _get_token(client, "pending_sup@example.com", "SupPass123!")

    admin_endpoints = [
        "/api/v1/admin/users",
        "/api/v1/admin/suppliers",
        "/api/v1/admin/products",
        "/api/v1/admin/orders",
        "/api/v1/admin/dashboard",
        "/api/v1/admin/audit-logs",
        "/api/v1/admin/error-logs",
    ]

    for ep in admin_endpoints:
        # 1. Unauthenticated -> 401
        res_anon = client.get(ep)
        assert res_anon.status_code == 401, f"{ep} allowed unauthenticated access"

        # 2. Customer -> 403
        res_cust = client.get(ep, headers={"Authorization": f"Bearer {customer_tok}"})
        assert res_cust.status_code == 403, f"{ep} allowed customer access"
        assert res_cust.get_json()["error"]["code"] == "forbidden"

        # 3. Supplier -> 403
        res_sup = client.get(ep, headers={"Authorization": f"Bearer {supplier_tok}"})
        assert res_sup.status_code == 403, f"{ep} allowed supplier access"
        assert res_sup.get_json()["error"]["code"] == "forbidden"


def test_admin_approve_supplier_creates_audit_log(client, app):
    """Verify admin approving a supplier transitions status and writes an audit log."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    sup_id = env["supplier_prof_id"]

    res = client.put(
        f"/api/v1/admin/suppliers/{sup_id}/approval",
        headers=headers,
        json={"status": "approved"},
    )
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["status"] == "approved"
    assert data["approved_by"] == env["admin_id"]

    # Verify audit log row was created
    with app.app_context():
        audit_entry = (
            db.session.query(AuditLogModel)
            .filter_by(action="supplier_status_update", entity_id=sup_id)
            .first()
        )
        assert audit_entry is not None
        assert audit_entry.user_id == env["admin_id"]
        assert audit_entry.entity_type == "supplier_profile"
        assert audit_entry.metadata_json["new_status"] == "approved"


def test_admin_deactivate_user_creates_audit_log(client, app):
    """Verify admin deactivating a user updates is_active and writes an audit log."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    cust_id = env["customer_id"]

    res = client.put(
        f"/api/v1/admin/users/{cust_id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["is_active"] is False

    with app.app_context():
        u = db.session.query(UserModel).filter_by(id=cust_id).first()
        assert u.is_active is False

        audit_entry = (
            db.session.query(AuditLogModel)
            .filter_by(action="user_status_update", entity_id=cust_id)
            .first()
        )
        assert audit_entry is not None
        assert audit_entry.metadata_json["is_active"] is False


def test_admin_deactivate_product_creates_audit_log(client, app):
    """Verify admin deactivating a product updates is_active and writes an audit log."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    prod_id = env["product_id"]

    res = client.put(
        f"/api/v1/admin/products/{prod_id}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert res.status_code == 200
    assert res.get_json()["data"]["is_active"] is False

    with app.app_context():
        p = db.session.query(ProductModel).filter_by(id=prod_id).first()
        assert p.is_active is False

        audit_entry = (
            db.session.query(AuditLogModel)
            .filter_by(action="product_status_update", entity_id=prod_id)
            .first()
        )
        assert audit_entry is not None
        assert audit_entry.metadata_json["is_active"] is False


def test_admin_dashboard_kpis(client, app):
    """Verify admin dashboard KPIs: total order count, revenue in paise, and low stock items."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    # Seed 1 paid order (60,000 paise) and 1 pending order (40,000 paise)
    with app.app_context():
        o1 = OrderModel(
            customer_id=env["customer_id"],
            status=OrderStatus.PAID.value,
            total_amount_paise=60000,
        )
        o2 = OrderModel(
            customer_id=env["customer_id"],
            status=OrderStatus.PENDING.value,
            total_amount_paise=40000,
        )
        db.session.add(o1)
        db.session.add(o2)
        db.session.commit()

    res = client.get("/api/v1/admin/dashboard", headers=headers)
    assert res.status_code == 200
    data = res.get_json()["data"]

    # Total orders = 2, paid revenue = 60,000 paise
    assert data["order_count"]["total"] == 2
    assert data["order_count"]["by_status"]["paid"] == 1
    assert data["order_count"]["by_status"]["pending"] == 1
    assert data["total_revenue_paise"] == 60000

    # Low stock items: our seeded product has stock_quantity = 3 (<= 5)
    assert data["low_stock_count"] >= 1
    low_stock_ids = [item["product_id"] for item in data["low_stock_items"]]
    assert env["product_id"] in low_stock_ids


def test_admin_flagged_prices_and_price_history(client, app):
    """Verify flagged price change listing and complete product price history."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    prod_id = env["product_id"]

    # First approve the supplier so they can edit prices
    client.put(
        f"/api/v1/admin/suppliers/{env['supplier_prof_id']}/approval",
        headers=headers,
        json={"status": "approved"},
    )

    # Supplier changes price by > 50% (from 15,000 to 25,000 paise -> +66.67%)
    sup_tok = _get_token(client, "pending_sup@example.com", "SupPass123!")
    sup_headers = {"Authorization": f"Bearer {sup_tok}"}
    price_res = client.put(
        f"/api/v1/supplier/products/{prod_id}/price",
        headers=sup_headers,
        json={"new_unit_price_paise": 25000},
    )
    assert price_res.status_code == 200
    assert price_res.get_json()["data"]["audit_flagged"] is True

    # 1. Inspect flagged prices endpoint
    flagged_res = client.get("/api/v1/admin/audit-logs/flagged-prices", headers=headers)
    assert flagged_res.status_code == 200
    flagged_data = flagged_res.get_json()["data"]
    assert len(flagged_data) >= 1
    flagged_log_id = flagged_data[0]["audit_log_id"]

    # 2. Acknowledge the flagged log
    review_res = client.put(
        f"/api/v1/admin/audit-logs/{flagged_log_id}/review",
        headers=headers,
        json={"needs_review": False, "review_note": "Approved currency fluctuation"},
    )
    assert review_res.status_code == 200

    # 3. Retrieve product price history
    history_res = client.get(
        f"/api/v1/admin/products/{prod_id}/price-history", headers=headers
    )
    assert history_res.status_code == 200
    history = history_res.get_json()["data"]
    assert len(history) >= 1
    assert history[0]["new_price_paise"] == 25000
    assert history[0]["old_price_paise"] == 15000


def test_admin_error_logs_ingestion_and_filtering(client, app):
    """Verify error log capture upon checkout failure and admin log filtering."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}

    # Simulate a failed checkout from customer
    cust_tok = _get_token(client, "customer_admin_test@example.com", "CustPass123!")
    cust_headers = {"Authorization": f"Bearer {cust_tok}"}

    # First approve supplier so their products can be purchased
    client.put(
        f"/api/v1/admin/suppliers/{env['supplier_prof_id']}/approval",
        headers=headers,
        json={"status": "approved"},
    )

    # Add item to cart and attempt checkout with failed payment
    add_res = client.post(
        "/api/v1/cart/items",
        headers=cust_headers,
        json={"product_id": env["product_id"], "quantity": 1},
    )
    assert add_res.status_code == 200
    client.post(
        "/api/v1/orders/checkout",
        headers=cust_headers,
        json={
            "expected_total_paise": 15000,
            "mock_payment_status": "failed",
        },
    )

    # Admin queries error-logs
    err_res = client.get(
        "/api/v1/admin/error-logs?error_code=payment_failed", headers=headers
    )
    assert err_res.status_code == 200
    logs = err_res.get_json()["data"]
    assert len(logs) >= 1
    assert logs[0]["error_code"] == "payment_failed"
    assert logs[0]["status_code"] == 402


def test_admin_update_category_and_delete_product(client, app):
    """Verify admin can correct product category/info and delete any product with audit logging."""
    env = _setup_admin_test_environment(app)
    admin_tok = _get_token(client, "superadmin@example.com", "AdminPass123!")
    headers = {"Authorization": f"Bearer {admin_tok}"}
    prod_id = env["product_id"]

    with app.app_context():
        new_cat = CategoryModel(name="Correct Category", slug="correct-category")
        db.session.add(new_cat)
        db.session.commit()
        new_cat_id = new_cat.id

    # 1. Admin moves product to correct category and fixes description
    upd_res = client.put(
        f"/api/v1/admin/products/{prod_id}",
        headers=headers,
        json={
            "category_id": new_cat_id,
            "description": "Corrected product specifications verified by admin.",
        },
    )
    assert upd_res.status_code == 200
    upd_data = upd_res.get_json()["data"]
    assert upd_data["category_id"] == new_cat_id
    assert upd_data["category_name"] == "Correct Category"

    # 2. Admin deletes the product
    del_res = client.delete(f"/api/v1/admin/products/{prod_id}", headers=headers)
    assert del_res.status_code == 200
    assert del_res.get_json()["data"]["is_deleted"] is True

    # 3. Verify both actions created audit logs and product is hidden from catalog
    assert client.get(f"/api/v1/products/{prod_id}").status_code == 404
    with app.app_context():
        upd_audit = AuditLogModel.query.filter_by(
            action="admin_product_update", entity_id=prod_id
        ).first()
        del_audit = AuditLogModel.query.filter_by(
            action="admin_product_delete", entity_id=prod_id
        ).first()
        assert upd_audit is not None
        assert del_audit is not None
