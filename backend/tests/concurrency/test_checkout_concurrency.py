"""Concurrency integration tests verifying pessimistic inventory locking during checkout."""

import concurrent.futures
import tempfile
from pathlib import Path

from app import create_app
from app.extensions import db
from app.middleware.error_handler import AppException
from app.models.category_model import CategoryModel
from app.models.order_model import OrderModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.services.auth_service import AuthService
from app.services.cart_service import CartService
from app.services.checkout_service import CheckoutService
from app.utils.constants import SupplierStatus, UserRole


def test_simultaneous_checkouts_prevent_overselling():
    """Verify that two simultaneous checkouts cannot oversell the last unit of stock.

    Acceptance scenario:
    - Product has stock_quantity = 1.
    - Two customers concurrently execute checkout for 1 unit each.
    - Exactly one checkout succeeds, and the other is rejected with 'insufficient_stock'.
    - Final stock_quantity is strictly 0, never -1.
    """
    temp_dir = tempfile.mkdtemp()
    db_path = Path(temp_dir) / "concurrency_test.db"
    db_uri = f"sqlite:///{db_path}"

    test_app = create_app(
        "testing",
        config_override={
            "SQLALCHEMY_DATABASE_URI": db_uri,
            "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"timeout": 30}},
        },
    )

    with test_app.app_context():
        db.create_all()

        # 1. Setup supplier and product with stock_quantity = 1
        sup_user = UserModel(
            email="sup_concurrent@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Concurrent Supplier",
            role=UserRole.SUPPLIER.value,
        )
        db.session.add(sup_user)
        db.session.flush()

        sup_prof = SupplierProfileModel(
            user_id=sup_user.id,
            company_name="Concurrent Electronics",
            tax_id="GSTCONCUR123",
            status=SupplierStatus.APPROVED.value,
        )
        db.session.add(sup_prof)
        db.session.flush()

        cat = CategoryModel(name="Limited Stock", slug="limited-stock-concur")
        db.session.add(cat)
        db.session.flush()

        prod = ProductModel(
            supplier_id=sup_prof.id,
            category_id=cat.id,
            title="Last Rare Chip",
            description="Only 1 unit in stock",
            unit_price_paise=50000,  # Rs 500
            stock_quantity=1,
            is_active=True,
            is_deleted=False,
        )
        db.session.add(prod)

        # 2. Setup two distinct customers
        cust1 = UserModel(
            email="buyer1@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Buyer One",
            role=UserRole.CUSTOMER.value,
        )
        cust2 = UserModel(
            email="buyer2@example.com",
            password_hash=AuthService.hash_password("Password123!"),
            full_name="Buyer Two",
            role=UserRole.CUSTOMER.value,
        )
        db.session.add(cust1)
        db.session.add(cust2)
        db.session.commit()

        prod_id = prod.id
        cust1_id = cust1.id
        cust2_id = cust2.id

        # 3. Both customers add the single unit to their cart
        CartService.add_item(cust1_id, prod_id, quantity=1)
        CartService.add_item(cust2_id, prod_id, quantity=1)

        db.session.remove()

    results = []
    errors = []

    def perform_checkout(cust_id: int):
        with test_app.app_context():
            try:
                order = CheckoutService.execute_checkout(
                    customer_id=cust_id,
                    expected_total_paise=50000,
                    payment_method="card",
                    mock_payment_status="success",
                )
                return {"success": True, "order_id": order.id, "customer_id": cust_id}
            except AppException as e:
                return {
                    "success": False,
                    "error_code": e.code,
                    "message": e.message,
                    "customer_id": cust_id,
                }
            except Exception as e:
                return {
                    "success": False,
                    "error_code": str(e),
                    "message": str(e),
                    "customer_id": cust_id,
                }
            finally:
                db.session.remove()

    try:
        # 4. Execute checkouts concurrently across 2 worker threads
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(perform_checkout, cust1_id),
                executor.submit(perform_checkout, cust2_id),
            ]
            for f in concurrent.futures.as_completed(futures):
                res = f.result()
                if res["success"]:
                    results.append(res)
                else:
                    errors.append(res)

        # Invariants verification:
        # 1. Exactly one checkout succeeded
        assert len(results) == 1, f"Expected 1 success, got {len(results)}: {results}, errors: {errors}"
        # 2. Exactly one checkout failed with insufficient_stock
        assert len(errors) == 1, f"Expected 1 error, got {len(errors)}: {errors}"
        assert errors[0]["error_code"] == "insufficient_stock", f"Error was: {errors[0]}"

        # 3. Final inventory integrity: stock is 0, never negative
        with test_app.app_context():
            final_prod = db.session.query(ProductModel).filter_by(id=prod_id).first()
            assert final_prod.stock_quantity == 0

            # Exactly 1 order exists for this product
            total_orders = db.session.query(OrderModel).count()
            assert total_orders == 1
            db.session.remove()

    finally:
        with test_app.app_context():
            db.session.remove()
            db.engine.dispose()
        try:
            if db_path.exists():
                db_path.unlink()
        except Exception:
            pass
