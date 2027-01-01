"""Supplier product management service containing all business logic, ownership checks, and audit alerts."""

from typing import Any, Dict, List, Tuple

from flask import current_app

from app.extensions import db
from app.middleware.error_handler import AppException
from app.models.audit_log_model import AuditLogModel
from app.models.category_model import CategoryModel
from app.models.price_history_model import PriceHistoryModel
from app.models.product_model import ProductModel
from app.models.user_model import UserModel
from app.utils.constants import ErrorCode
from app.utils.product_validators import (
    validate_create_product_payload,
    validate_price_update_payload,
    validate_update_product_payload,
)
from app.utils.validators import ValidationError


class SupplierProductService:
    """Service governing supplier product creation, editing, soft-deletion, and price history tracking."""

    @staticmethod
    def _verify_supplier_profile(user: UserModel) -> int:
        """Verify user has an associated supplier profile and return profile ID."""
        if not user.supplier_profile:
            raise AppException(
                message="Supplier profile not found.",
                code=ErrorCode.FORBIDDEN.value,
                status_code=403,
            )
        return user.supplier_profile.id

    @classmethod
    def _get_product_with_ownership_check(cls, product_id: int, user: UserModel) -> ProductModel:
        """Fetch product verifying it exists, is not soft-deleted, and belongs to the supplier."""
        supplier_profile_id = cls._verify_supplier_profile(user)

        product = db.session.get(ProductModel, product_id)
        if not product or product.is_deleted:
            raise AppException(
                message="Product not found or has been removed.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        if product.supplier_id != supplier_profile_id:
            raise AppException(
                message="You do not have permission to manage this product.",
                code=ErrorCode.FORBIDDEN.value,
                status_code=403,
            )

        return product

    @classmethod
    def create_product(cls, user: UserModel, raw_data: Dict[str, Any]) -> ProductModel:
        """Create a new electronic goods listing owned by the authenticated supplier."""
        supplier_profile_id = cls._verify_supplier_profile(user)
        data = validate_create_product_payload(raw_data)

        # Verify category exists and is active
        category = db.session.get(CategoryModel, data["category_id"])
        if not category or not category.is_active:
            raise ValidationError(
                message="Specified category does not exist or is inactive.",
                details={"category_id": "Invalid or inactive category."},
            )

        product = ProductModel(
            supplier_id=supplier_profile_id,
            category_id=data["category_id"],
            title=data["title"],
            description=data["description"],
            image_url=data.get("image_url"),
            unit_price_paise=data["unit_price_paise"],
            stock_quantity=data["stock_quantity"],
            is_active=data["is_active"],
            is_deleted=False,
        )
        db.session.add(product)
        db.session.commit()
        return product

    @classmethod
    def update_product_metadata(
        cls,
        product_id: int,
        user: UserModel,
        raw_data: Dict[str, Any],
    ) -> ProductModel:
        """Update product title, description, stock, category, or active status (excluding price)."""
        product = cls._get_product_with_ownership_check(product_id, user)
        data = validate_update_product_payload(raw_data)

        if "category_id" in data:
            category = db.session.get(CategoryModel, data["category_id"])
            if not category or not category.is_active:
                raise ValidationError(
                    message="Specified category does not exist or is inactive.",
                    details={"category_id": "Invalid or inactive category."},
                )
            product.category_id = data["category_id"]

        if "title" in data:
            product.title = data["title"]
        if "description" in data:
            product.description = data["description"]
        if "image_url" in data:
            product.image_url = data["image_url"]
        if "stock_quantity" in data:
            product.stock_quantity = data["stock_quantity"]
        if "is_active" in data:
            product.is_active = data["is_active"]

        db.session.commit()
        return product

    @classmethod
    def update_product_price(
        cls,
        product_id: int,
        user: UserModel,
        raw_data: Dict[str, Any],
    ) -> Tuple[ProductModel, int, float, bool]:
        """Mutate product unit price atomically with price_history and 50% alert auditing.

        Returns (product, old_price_paise, percent_change, audit_flagged).
        """
        product = cls._get_product_with_ownership_check(product_id, user)
        new_price_paise = validate_price_update_payload(raw_data)
        old_price_paise = product.unit_price_paise

        # No-op if price unchanged
        if new_price_paise == old_price_paise:
            return product, old_price_paise, 0.0, False

        # 1. Update product unit price
        product.unit_price_paise = new_price_paise

        # 2. Record immutable price history in the same transaction
        history_entry = PriceHistoryModel(
            product_id=product.id,
            old_price_paise=old_price_paise,
            new_price_paise=new_price_paise,
            changed_by=user.id,
        )
        db.session.add(history_entry)

        # 3. Calculate percentage change
        percent_change = abs(new_price_paise - old_price_paise) / old_price_paise * 100.0
        alert_threshold = float(current_app.config.get("PRICE_CHANGE_ALERT_PERCENT", 50.0))
        audit_flagged = percent_change >= alert_threshold

        # 4. If change >= threshold, write audit_logs entry flagged needs_review = True
        if audit_flagged:
            audit_entry = AuditLogModel(
                user_id=user.id,
                action="price_update",
                entity_type="product",
                entity_id=product.id,
                needs_review=True,
                metadata_json={
                    "old_price_paise": old_price_paise,
                    "new_price_paise": new_price_paise,
                    "percent_change": round(percent_change, 2),
                    "threshold_percent": alert_threshold,
                },
            )
            db.session.add(audit_entry)

        db.session.commit()
        return product, old_price_paise, percent_change, audit_flagged

    @classmethod
    def soft_delete_product(cls, product_id: int, user: UserModel) -> None:
        """Soft-delete a product owned by the supplier."""
        product = cls._get_product_with_ownership_check(product_id, user)
        product.is_deleted = True
        product.is_active = False
        db.session.commit()

    @classmethod
    def list_supplier_products(
        cls,
        user: UserModel,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[ProductModel], int]:
        """List all products owned by this supplier (including active and soft-deleted)."""
        supplier_profile_id = cls._verify_supplier_profile(user)

        query = ProductModel.query.filter_by(supplier_id=supplier_profile_id)
        total = query.count()
        offset = (page - 1) * limit
        products = query.order_by(ProductModel.created_at.desc()).offset(offset).limit(limit).all()
        return products, total
