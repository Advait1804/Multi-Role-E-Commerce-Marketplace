"""Integration tests verifying Authentication and Role-Based Access Control (RBAC) invariants.

Acceptance Criteria Verified:
1. A customer gets 403 on supplier and admin routes.
2. A pending supplier cannot manage products (gets 403 supplier_pending).
3. Public signup cannot create an admin (returns 400 validation_error).
4. Password hashes are never returned in any response.
5. Rate limiting on auth routes enforces 429 after threshold.
"""

from app.extensions import db
from app.models.category_model import CategoryModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.utils.constants import SupplierStatus


def test_public_signup_cannot_create_admin(client):
    """Verify that public registration endpoint strictly rejects admin creation."""
    payload = {
        "email": "hacker_admin@example.com",
        "password": "HackerPassword123!",
        "full_name": "Hacker Admin",
        "role": "admin",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 400

    data = response.get_json()
    assert data["success"] is False
    assert data["error"]["code"] == "validation_error"
    assert "Admin accounts cannot be registered publicly" in data["error"]["message"]

    # Verify no admin user exists in DB
    user = UserModel.query.filter_by(email="hacker_admin@example.com").first()
    assert user is None


def test_customer_forbidden_on_supplier_and_admin_routes(client):
    """Verify that an authenticated customer gets 403 on supplier and admin routes."""
    # 1. Register customer
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer_role_test@example.com",
            "password": "Password123!",
            "full_name": "Role Test Customer",
            "role": "customer",
        },
    )
    assert reg_res.status_code == 201

    # 2. Login to get token
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "customer_role_test@example.com",
            "password": "Password123!",
        },
    )
    assert login_res.status_code == 200
    token = login_res.get_json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Customer can access customer route
    cust_res = client.get("/api/v1/customer/dashboard", headers=headers)
    assert cust_res.status_code == 200
    assert cust_res.get_json()["success"] is True

    # 4. Customer CANNOT access supplier route (403 forbidden)
    supp_res = client.post("/api/v1/supplier/products", headers=headers)
    assert supp_res.status_code == 403
    supp_data = supp_res.get_json()
    assert supp_data["success"] is False
    assert supp_data["error"]["code"] == "forbidden"

    # 5. Customer CANNOT access admin route (403 forbidden)
    admin_res = client.get("/api/v1/admin/users", headers=headers)
    assert admin_res.status_code == 403
    admin_data = admin_res.get_json()
    assert admin_data["success"] is False
    assert admin_data["error"]["code"] == "forbidden"


def test_pending_supplier_cannot_manage_products_until_approved(client, app):
    """Verify that a newly registered supplier starts as pending and cannot manage products.

    Once approved by an admin, the supplier is granted access.
    """
    # 1. Register supplier
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "pending_supplier@example.com",
            "password": "Password123!",
            "full_name": "Pending Rep",
            "role": "supplier",
            "supplier_profile": {
                "company_name": "Pending Hardware Ltd",
                "tax_id": "GSTIN123999",
            },
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.get_json()
    assert reg_data["data"]["role"] == "supplier"
    assert reg_data["data"]["supplier_status"] == "pending"

    # 2. Login supplier
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "pending_supplier@example.com",
            "password": "Password123!",
        },
    )
    assert login_res.status_code == 200
    token = login_res.get_json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Pending supplier attempts product management -> 403 supplier_pending
    write_res = client.post("/api/v1/supplier/products", headers=headers)
    assert write_res.status_code == 403
    write_data = write_res.get_json()
    assert write_data["success"] is False
    assert write_data["error"]["code"] == "supplier_pending"
    assert "pending" in write_data["error"]["message"]

    # 4. Admin approves the supplier
    with app.app_context():
        user = UserModel.query.filter_by(email="pending_supplier@example.com").first()
        profile = SupplierProfileModel.query.filter_by(user_id=user.id).first()
        profile.status = SupplierStatus.APPROVED.value
        cat = CategoryModel(name="General", slug="general-test-rbac")
        db.session.add(cat)
        db.session.commit()
        cat_id = cat.id

    # 5. Approved supplier now successfully accesses product management -> 201 Created
    approved_res = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={
            "title": "Approved Product",
            "category_id": cat_id,
            "unit_price_paise": 10000,
            "stock_quantity": 5,
        },
    )
    assert approved_res.status_code == 201
    approved_data = approved_res.get_json()
    assert approved_data["success"] is True
    assert approved_data["data"]["title"] == "Approved Product"


def test_password_hashes_are_never_returned(client):
    """Verify that password_hash is never exposed across any endpoint responses."""
    # Register customer
    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "safe_pass@example.com",
            "password": "SuperSecretPass123!",
            "full_name": "Safe User",
            "role": "customer",
        },
    )
    assert reg_res.status_code == 201
    reg_text = reg_res.get_data(as_text=True)
    assert "password_hash" not in reg_text
    assert "SuperSecretPass123!" not in reg_text

    # Login
    login_res = client.post(
        "/api/v1/auth/login",
        json={
            "email": "safe_pass@example.com",
            "password": "SuperSecretPass123!",
        },
    )
    assert login_res.status_code == 200
    login_text = login_res.get_data(as_text=True)
    assert "password_hash" not in login_text
    assert "SuperSecretPass123!" not in login_text

    token = login_res.get_json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # GET /me
    me_res = client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    me_text = me_res.get_data(as_text=True)
    assert "password_hash" not in me_text
    assert "SuperSecretPass123!" not in me_text


def test_unauthenticated_request_returns_401(client):
    """Verify that accessing protected endpoints without a token returns 401 unauthorized."""
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401
    data = res.get_json()
    assert data["success"] is False
    assert data["error"]["code"] == "unauthorized"


def test_rate_limiting_on_auth_login(client):
    """Verify rate limiter blocks brute force attempts after threshold."""
    client_ip = "192.168.1.100"
    headers = {"X-Forwarded-For": client_ip}
    payload = {"email": "rate_test@example.com", "password": "DummyPassword123!"}

    # Send 10 requests within limit
    for _ in range(10):
        client.post("/api/v1/auth/login", json=payload, headers=headers)

    # 11th request must be rejected with 429
    blocked_res = client.post("/api/v1/auth/login", json=payload, headers=headers)
    assert blocked_res.status_code == 429
    data = blocked_res.get_json()
    assert data["success"] is False
    assert data["error"]["code"] == "rate_limit_exceeded"
    assert "retry_after_seconds" in data["error"]["details"]
