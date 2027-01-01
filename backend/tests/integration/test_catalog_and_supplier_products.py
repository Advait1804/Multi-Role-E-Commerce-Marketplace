"""Integration tests verifying supplier product management, public catalog, and pricing invariants.

Acceptance Criteria Tested:
1. Cross-supplier access attempts return 403 forbidden.
2. Validation failures for non-positive price, negative stock, and invalid category return 400.
3. Public catalog pagination, keyword search, and category filtering.
4. Every price update atomically records a price_history row.
5. Price change >= PRICE_CHANGE_ALERT_PERCENT creates an audit_logs entry flagged needs_review=True; changes below threshold do not.
6. A placed order preserves its original snapshotted price and line total after a supplier edits the product price.
"""

from app.extensions import db
from app.models.audit_log_model import AuditLogModel
from app.models.category_model import CategoryModel
from app.models.order_item_model import OrderItemModel
from app.models.order_model import OrderModel
from app.models.price_history_model import PriceHistoryModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.utils.constants import OrderStatus, SupplierStatus, UserRole


def _create_approved_supplier(client, app, email, company):
    """Helper to register and approve a supplier account."""
    client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": f"{company} Rep",
            "role": "supplier",
            "supplier_profile": {
                "company_name": company,
                "tax_id": "GST12345",
            },
        },
    )
    with app.app_context():
        user = UserModel.query.filter_by(email=email).first()
        profile = SupplierProfileModel.query.filter_by(user_id=user.id).first()
        profile.status = SupplierStatus.APPROVED.value
        db.session.commit()

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    token = login_res.get_json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_cross_supplier_access_forbidden(client, app):
    """Verify that a supplier cannot update, change price, or soft-delete another supplier's product."""
    # 1. Setup Category
    with app.app_context():
        cat = CategoryModel(name="Electronics", slug="electronics")
        db.session.add(cat)
        db.session.commit()
        cat_id = cat.id

    # 2. Setup Supplier A and Supplier B
    headers_a = _create_approved_supplier(client, app, "supplier_a@example.com", "Alpha Corp")
    headers_b = _create_approved_supplier(client, app, "supplier_b@example.com", "Beta Corp")

    # 3. Supplier A creates a product
    create_res = client.post(
        "/api/v1/supplier/products",
        headers=headers_a,
        json={
            "title": "Alpha Microcontroller",
            "category_id": cat_id,
            "unit_price_paise": 25000,
            "stock_quantity": 40,
        },
    )
    assert create_res.status_code == 201
    product_id = create_res.get_json()["data"]["id"]

    # 4. Supplier B attempts to update Supplier A's product -> 403 Forbidden
    update_res = client.put(
        f"/api/v1/supplier/products/{product_id}",
        headers=headers_b,
        json={"title": "Hacked Title"},
    )
    assert update_res.status_code == 403
    assert update_res.get_json()["error"]["code"] == "forbidden"

    # 5. Supplier B attempts to change Supplier A's price -> 403 Forbidden
    price_res = client.put(
        f"/api/v1/supplier/products/{product_id}/price",
        headers=headers_b,
        json={"new_unit_price_paise": 1000},
    )
    assert price_res.status_code == 403
    assert price_res.get_json()["error"]["code"] == "forbidden"

    # 6. Supplier B attempts to soft-delete Supplier A's product -> 403 Forbidden
    delete_res = client.delete(
        f"/api/v1/supplier/products/{product_id}",
        headers=headers_b,
    )
    assert delete_res.status_code == 403
    assert delete_res.get_json()["error"]["code"] == "forbidden"


def test_product_validation_failures(client, app):
    """Verify validation rules: positive price, non-negative stock, valid category."""
    headers = _create_approved_supplier(client, app, "val_supplier@example.com", "Val Corp")

    with app.app_context():
        cat = CategoryModel(name="Robotics", slug="robotics")
        db.session.add(cat)
        db.session.commit()
        cat_id = cat.id

    # Zero price fails
    res_zero_price = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={"title": "Robot Arm", "category_id": cat_id, "unit_price_paise": 0},
    )
    assert res_zero_price.status_code == 400
    assert res_zero_price.get_json()["error"]["code"] == "validation_error"

    # Negative stock fails
    res_neg_stock = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={
            "title": "Robot Arm",
            "category_id": cat_id,
            "unit_price_paise": 5000,
            "stock_quantity": -10,
        },
    )
    assert res_neg_stock.status_code == 400
    assert res_neg_stock.get_json()["error"]["code"] == "validation_error"

    # Non-existent category fails
    res_bad_cat = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={"title": "Robot Arm", "category_id": 99999, "unit_price_paise": 5000},
    )
    assert res_bad_cat.status_code == 400
    assert res_bad_cat.get_json()["error"]["code"] == "validation_error"


def test_public_catalog_search_and_pagination(client, app):
    """Verify catalog search, category filtering, and pagination metadata."""
    headers = _create_approved_supplier(client, app, "catalog_supp@example.com", "Catalog Tech")

    with app.app_context():
        c1 = CategoryModel(name="Sensors", slug="sensors")
        c2 = CategoryModel(name="Displays", slug="displays")
        db.session.add_all([c1, c2])
        db.session.commit()
        c1_id, c2_id = c1.id, c2.id

    # Create 5 products
    for i in range(1, 4):
        client.post(
            "/api/v1/supplier/products",
            headers=headers,
            json={
                "title": f"Temperature Sensor Pro {i}",
                "description": "High precision temp sensor",
                "category_id": c1_id,
                "unit_price_paise": 10000 * i,
                "stock_quantity": 10 * i,
            },
        )
    for i in range(1, 3):
        client.post(
            "/api/v1/supplier/products",
            headers=headers,
            json={
                "title": f"OLED Display Module {i}",
                "description": "128x64 I2C display",
                "category_id": c2_id,
                "unit_price_paise": 20000 * i,
                "stock_quantity": 5 * i,
            },
        )

    # 1. Paginated list (page 1, limit 2)
    p1_res = client.get("/api/v1/products?page=1&limit=2")
    assert p1_res.status_code == 200
    p1_data = p1_res.get_json()
    assert len(p1_data["data"]) == 2
    assert p1_data["meta"]["total"] == 5
    assert p1_data["meta"]["total_pages"] == 3

    # 2. Category filter
    cat_res = client.get(f"/api/v1/products?category_id={c1_id}")
    assert cat_res.status_code == 200
    cat_data = cat_res.get_json()
    assert cat_data["meta"]["total"] == 3
    assert all("Sensor" in item["title"] for item in cat_data["data"])

    # 3. Search query
    search_res = client.get("/api/v1/products?search=oled")
    assert search_res.status_code == 200
    search_data = search_res.get_json()
    assert search_data["meta"]["total"] == 2
    assert all("OLED" in item["title"] for item in search_data["data"])


def test_soft_deleted_product_hidden_from_public(client, app):
    """Verify soft-deleted products do not appear in catalog or detail views."""
    headers = _create_approved_supplier(client, app, "del_supp@example.com", "Delete Corp")

    with app.app_context():
        c = CategoryModel(name="Components", slug="components")
        db.session.add(c)
        db.session.commit()
        c_id = c.id

    create_res = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={"title": "Resistor Pack", "category_id": c_id, "unit_price_paise": 500},
    )
    product_id = create_res.get_json()["data"]["id"]

    # Public can see it initially
    assert client.get(f"/api/v1/products/{product_id}").status_code == 200

    # Supplier soft-deletes product
    del_res = client.delete(f"/api/v1/supplier/products/{product_id}", headers=headers)
    assert del_res.status_code == 200

    # Public catalog detail returns 404
    detail_res = client.get(f"/api/v1/products/{product_id}")
    assert detail_res.status_code == 404

    # Public catalog list does not include it
    list_res = client.get("/api/v1/products")
    product_ids = [p["id"] for p in list_res.get_json()["data"]]
    assert product_id not in product_ids


def test_price_history_and_alert_threshold(client, app):
    """Verify atomic price_history recording and that changes >= 50% flag needs_review in audit_logs."""
    headers = _create_approved_supplier(client, app, "price_supp@example.com", "Price Tech")

    with app.app_context():
        c = CategoryModel(name="Power", slug="power")
        db.session.add(c)
        db.session.commit()
        c_id = c.id

    # Create product at Rs 100.00 (10000 paise)
    create_res = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={"title": "Power Supply 5V", "category_id": c_id, "unit_price_paise": 10000},
    )
    product_id = create_res.get_json()["data"]["id"]

    # Step 1: Price change below threshold (+20%: 10000 -> 12000 paise)
    res_minor = client.put(
        f"/api/v1/supplier/products/{product_id}/price",
        headers=headers,
        json={"new_unit_price_paise": 12000},
    )
    assert res_minor.status_code == 200
    minor_data = res_minor.get_json()["data"]
    assert minor_data["old_unit_price_paise"] == 10000
    assert minor_data["new_unit_price_paise"] == 12000
    assert minor_data["percent_change"] == 20.0
    assert minor_data["audit_flagged"] is False

    with app.app_context():
        # Verify price_history written
        history = PriceHistoryModel.query.filter_by(product_id=product_id).all()
        assert len(history) == 1
        assert history[0].old_price_paise == 10000
        assert history[0].new_price_paise == 12000

        # Verify NO flagged audit log created
        flagged_audits = AuditLogModel.query.filter_by(
            entity_id=product_id, needs_review=True
        ).all()
        assert len(flagged_audits) == 0

    # Step 2: Price change >= 50% (+66.67%: 12000 -> 20000 paise)
    res_major = client.put(
        f"/api/v1/supplier/products/{product_id}/price",
        headers=headers,
        json={"new_unit_price_paise": 20000},
    )
    assert res_major.status_code == 200
    major_data = res_major.get_json()["data"]
    assert major_data["old_unit_price_paise"] == 12000
    assert major_data["new_unit_price_paise"] == 20000
    assert major_data["percent_change"] == 66.67
    assert major_data["audit_flagged"] is True

    with app.app_context():
        # Verify second price_history written
        history = (
            PriceHistoryModel.query.filter_by(product_id=product_id)
            .order_by(PriceHistoryModel.id.asc())
            .all()
        )
        assert len(history) == 2
        assert history[1].old_price_paise == 12000
        assert history[1].new_price_paise == 20000

        # Verify audit_logs entry with needs_review = True created!
        audit = AuditLogModel.query.filter_by(entity_id=product_id, needs_review=True).first()
        assert audit is not None
        assert audit.action == "price_update"
        assert audit.metadata_json["old_price_paise"] == 12000
        assert audit.metadata_json["new_price_paise"] == 20000
        assert audit.metadata_json["percent_change"] == 66.67


def test_placed_order_retains_snapshotted_price_after_price_edit(client, app):
    """Verify Business Rule BR-03: Placed orders never change when a supplier edits product price."""
    # 1. Setup Supplier and Product
    headers = _create_approved_supplier(client, app, "order_supp@example.com", "Order Supplier")

    with app.app_context():
        c = CategoryModel(name="Modules", slug="modules")
        db.session.add(c)
        db.session.commit()
        c_id = c.id

    create_res = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={"title": "Relay Module 4-Channel", "category_id": c_id, "unit_price_paise": 20000},
    )
    product_id = create_res.get_json()["data"]["id"]

    # 2. Place an order for customer at initial price (20000 paise * 2 units = 40000 paise)
    with app.app_context():
        customer = UserModel(
            email="order_customer@example.com",
            password_hash="dummy_hash",
            full_name="Order Customer",
            role=UserRole.CUSTOMER.value,
        )
        db.session.add(customer)
        db.session.flush()

        order = OrderModel(
            customer_id=customer.id,
            status=OrderStatus.PAID.value,
            total_amount_paise=40000,
        )
        db.session.add(order)
        db.session.flush()

        order_item = OrderItemModel(
            order_id=order.id,
            product_id=product_id,
            quantity=2,
            unit_price_paise=20000,
            line_total_paise=40000,
        )
        db.session.add(order_item)
        db.session.commit()
        order_id = order.id

    # 3. Supplier updates product price to 50,000 paise (Rs 500)
    price_res = client.put(
        f"/api/v1/supplier/products/{product_id}/price",
        headers=headers,
        json={"new_unit_price_paise": 50000},
    )
    assert price_res.status_code == 200

    # 4. Verify product's current live price is updated
    with app.app_context():
        live_product = db.session.get(ProductModel, product_id)
        assert live_product.unit_price_paise == 50000

        # 5. Verify placed order snapshot price and line total REMAIN UNCHANGED
        saved_item = OrderItemModel.query.filter_by(order_id=order_id).first()
        assert saved_item.unit_price_paise == 20000
        assert saved_item.line_total_paise == 40000

        saved_order = db.session.get(OrderModel, order_id)
        assert saved_order.total_amount_paise == 40000


def test_supplier_profile_and_product_photo_upload(client, app):
    """Verify supplier profile endpoint and product photo upload & serialization."""
    import io

    headers = _create_approved_supplier(client, app, "photo_supp@example.com", "Photo Corp")

    # 1. Supplier profile endpoint
    prof_res = client.get("/api/v1/supplier/profile", headers=headers)
    assert prof_res.status_code == 200
    assert prof_res.get_json()["data"]["company_name"] == "Photo Corp"
    assert prof_res.get_json()["data"]["status"] == "approved"

    # 2. Upload SVG photo
    upload_res = client.post(
        "/api/v1/supplier/uploads",
        headers=headers,
        data={"file": (io.BytesIO(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>"), "test_chip.svg")},
        content_type="multipart/form-data",
    )
    assert upload_res.status_code == 201
    image_url = upload_res.get_json()["data"]["image_url"]
    assert image_url.startswith("/api/v1/uploads/")

    # 3. Fetch uploaded image
    img_res = client.get(image_url)
    assert img_res.status_code == 200

    # 4. Create product with image_url and update photo
    with app.app_context():
        c = CategoryModel(name="Boards", slug="boards")
        db.session.add(c)
        db.session.commit()
        c_id = c.id

    create_res = client.post(
        "/api/v1/supplier/products",
        headers=headers,
        json={
            "title": "FPGA Board",
            "description": "Cyclone IV FPGA",
            "image_url": image_url,
            "category_id": c_id,
            "unit_price_paise": 150000,
            "stock_quantity": 10,
        },
    )
    assert create_res.status_code == 201
    prod_data = create_res.get_json()["data"]
    assert prod_data["image_url"] == image_url

    # 5. Public detail exposes image_url
    detail_res = client.get(f"/api/v1/products/{prod_data['id']}")
    assert detail_res.status_code == 200
    assert detail_res.get_json()["data"]["image_url"] == image_url
