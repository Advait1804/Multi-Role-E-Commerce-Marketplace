"""Admin domain service handling platform governance, observability, and auditing."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func

from app.extensions import db
from app.middleware.error_handler import AppException
from app.models.audit_log_model import AuditLogModel
from app.models.category_model import CategoryModel
from app.models.error_log_model import ErrorLogModel
from app.models.order_model import OrderModel
from app.models.price_history_model import PriceHistoryModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel
from app.services.audit_service import AuditService
from app.utils.constants import ErrorCode, OrderStatus, SupplierStatus, UserRole
from app.utils.product_validators import validate_update_product_payload


class AdminService:
    """Service providing administrative queries, state mutations, and analytics."""

    # -------------------------------------------------------------------------
    # 1. User Governance
    # -------------------------------------------------------------------------
    @staticmethod
    def list_users(
        search: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[UserModel], int]:
        """List and search users with pagination."""
        query = db.session.query(UserModel)

        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                (UserModel.email.ilike(pattern)) | (UserModel.full_name.ilike(pattern))
            )
        if role:
            query = query.filter(UserModel.role == role.strip().lower())
        if is_active is not None:
            query = query.filter(UserModel.is_active.is_(is_active))

        total = query.count()
        users = (
            query.order_by(UserModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return users, total

    @staticmethod
    def update_user_status(admin_id: int, user_id: int, is_active: bool) -> UserModel:
        """Activate or deactivate a user account and write an audit log."""
        user = db.session.query(UserModel).filter_by(id=user_id).first()
        if not user:
            raise AppException(
                message="User not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        if user.role == UserRole.ADMIN.value and user.id == admin_id and not is_active:
            raise AppException(
                message="Admin cannot deactivate their own account.",
                code=ErrorCode.BAD_REQUEST.value,
                status_code=400,
            )

        user.is_active = is_active
        db.session.commit()

        AuditService.record_action(
            admin_id=admin_id,
            action="user_status_update",
            entity_type="user",
            entity_id=user.id,
            metadata={"is_active": is_active, "email": user.email, "role": user.role},
        )
        return user

    # -------------------------------------------------------------------------
    # 2. Supplier Governance
    # -------------------------------------------------------------------------
    @staticmethod
    def list_suppliers(
        search: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[SupplierProfileModel], int]:
        """List and search suppliers with pagination."""
        query = db.session.query(SupplierProfileModel).join(UserModel, SupplierProfileModel.user_id == UserModel.id)

        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                (SupplierProfileModel.company_name.ilike(pattern))
                | (SupplierProfileModel.tax_id.ilike(pattern))
                | (UserModel.full_name.ilike(pattern))
                | (UserModel.email.ilike(pattern))
            )
        if status:
            query = query.filter(SupplierProfileModel.status == status.strip().lower())

        total = query.count()
        suppliers = (
            query.order_by(SupplierProfileModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return suppliers, total

    @staticmethod
    def update_supplier_status(
        admin_id: int, supplier_id: int, status: str
    ) -> SupplierProfileModel:
        """Approve, reject, or suspend a supplier and write an audit log."""
        valid_statuses = {s.value for s in SupplierStatus}
        normalized_status = status.strip().lower()
        if normalized_status not in valid_statuses:
            raise AppException(
                message=f"Invalid supplier status '{status}'. Must be one of: {sorted(valid_statuses)}.",
                code=ErrorCode.VALIDATION_ERROR.value,
                status_code=400,
                details={"status": f"Must be in {sorted(valid_statuses)}"},
            )

        supplier = (
            db.session.query(SupplierProfileModel).filter_by(id=supplier_id).first()
        )
        if not supplier:
            raise AppException(
                message="Supplier profile not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        old_status = supplier.status
        supplier.status = normalized_status
        if normalized_status == SupplierStatus.APPROVED.value:
            supplier.approved_by = admin_id
            supplier.approved_at = datetime.now(timezone.utc)

        db.session.commit()

        AuditService.record_action(
            admin_id=admin_id,
            action="supplier_status_update",
            entity_type="supplier_profile",
            entity_id=supplier.id,
            metadata={
                "old_status": old_status,
                "new_status": normalized_status,
                "company_name": supplier.company_name,
            },
        )
        return supplier

    # -------------------------------------------------------------------------
    # 3. Product Governance
    # -------------------------------------------------------------------------
    @staticmethod
    def list_products(
        search: Optional[str] = None,
        supplier_id: Optional[int] = None,
        category_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        is_deleted: Optional[bool] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[ProductModel], int]:
        """List and search all products across the platform."""
        query = db.session.query(ProductModel)

        if search:
            pattern = f"%{search.strip()}%"
            query = query.filter(
                (ProductModel.title.ilike(pattern))
                | (ProductModel.description.ilike(pattern))
            )
        if supplier_id is not None:
            query = query.filter(ProductModel.supplier_id == supplier_id)
        if category_id is not None:
            query = query.filter(ProductModel.category_id == category_id)
        if is_active is not None:
            query = query.filter(ProductModel.is_active.is_(is_active))
        if is_deleted is not None:
            query = query.filter(ProductModel.is_deleted.is_(is_deleted))

        total = query.count()
        products = (
            query.order_by(ProductModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return products, total

    @staticmethod
    def update_product_status(
        admin_id: int, product_id: int, is_active: bool
    ) -> ProductModel:
        """Activate or deactivate a product and write an audit log."""
        product = db.session.query(ProductModel).filter_by(id=product_id).first()
        if not product or product.is_deleted:
            raise AppException(
                message="Product not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        product.is_active = is_active
        db.session.commit()

        AuditService.record_action(
            admin_id=admin_id,
            action="product_status_update",
            entity_type="product",
            entity_id=product.id,
            metadata={"is_active": is_active, "title": product.title},
        )
        return product

    @staticmethod
    def update_product_details(
        admin_id: int, product_id: int, raw_data: Dict[str, Any]
    ) -> ProductModel:
        """Update product category, title, description, or active state to fix wrong info or category."""
        product = db.session.query(ProductModel).filter_by(id=product_id).first()
        if not product or product.is_deleted:
            raise AppException(
                message="Product not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        data = validate_update_product_payload(raw_data)
        changes: Dict[str, Any] = {}

        if "category_id" in data:
            category = db.session.get(CategoryModel, data["category_id"])
            if not category or not category.is_active:
                raise AppException(
                    message="Specified category does not exist or is inactive.",
                    code=ErrorCode.VALIDATION_ERROR.value,
                    status_code=400,
                    details={"category_id": "Invalid or inactive category."},
                )
            if product.category_id != data["category_id"]:
                changes["old_category_id"] = product.category_id
                changes["new_category_id"] = data["category_id"]
            product.category_id = data["category_id"]

        if "title" in data:
            if product.title != data["title"]:
                changes["old_title"] = product.title
                changes["new_title"] = data["title"]
            product.title = data["title"]

        if "description" in data:
            product.description = data["description"]
            changes["description_updated"] = True

        if "is_active" in data:
            product.is_active = data["is_active"]
            changes["is_active"] = data["is_active"]

        db.session.commit()

        AuditService.record_action(
            admin_id=admin_id,
            action="admin_product_update",
            entity_type="product",
            entity_id=product.id,
            metadata={"title": product.title, "changes": changes},
        )
        return product

    @staticmethod
    def delete_product(admin_id: int, product_id: int) -> ProductModel:
        """Soft-delete any product on the platform and write an audit log."""
        product = db.session.query(ProductModel).filter_by(id=product_id).first()
        if not product or product.is_deleted:
            raise AppException(
                message="Product not found or already deleted.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        product.is_deleted = True
        product.is_active = False
        db.session.commit()

        AuditService.record_action(
            admin_id=admin_id,
            action="admin_product_delete",
            entity_type="product",
            entity_id=product.id,
            metadata={"title": product.title, "supplier_id": product.supplier_id},
        )
        return product

    @staticmethod
    def get_product_price_history(product_id: int) -> List[PriceHistoryModel]:
        """Retrieve complete immutable price revision history for a specific product."""
        product = db.session.query(ProductModel).filter_by(id=product_id).first()
        if not product:
            raise AppException(
                message="Product not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        return (
            db.session.query(PriceHistoryModel)
            .filter_by(product_id=product_id)
            .order_by(PriceHistoryModel.changed_at.desc())
            .all()
        )

    # -------------------------------------------------------------------------
    # 4. Order Governance
    # -------------------------------------------------------------------------
    @staticmethod
    def list_orders(
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[OrderModel], int]:
        """List and filter orders across all platform customers."""
        query = db.session.query(OrderModel)

        if status:
            query = query.filter(OrderModel.status == status.strip().lower())
        if customer_id is not None:
            query = query.filter(OrderModel.customer_id == customer_id)

        total = query.count()
        orders = (
            query.order_by(OrderModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return orders, total

    # -------------------------------------------------------------------------
    # 5. Dashboard KPIs & Analytics
    # -------------------------------------------------------------------------
    @staticmethod
    def get_dashboard_stats(low_stock_threshold: int = 5) -> Dict[str, Any]:
        """Aggregate high-level platform health metrics and KPIs."""
        # 1. Total order counts and status breakdown
        order_counts_by_status = (
            db.session.query(OrderModel.status, func.count(OrderModel.id))
            .group_by(OrderModel.status)
            .all()
        )
        status_breakdown = {status: count for status, count in order_counts_by_status}
        total_order_count = sum(status_breakdown.values())

        # 2. Total revenue from paid orders in integer paise
        revenue_sum = (
            db.session.query(func.coalesce(func.sum(OrderModel.total_amount_paise), 0))
            .filter(OrderModel.status == OrderStatus.PAID.value)
            .scalar()
        )

        # 3. Low-stock inventory items
        low_stock_products = (
            db.session.query(ProductModel)
            .filter(
                ProductModel.stock_quantity <= low_stock_threshold,
                ProductModel.is_active.is_(True),
                ProductModel.is_deleted.is_(False),
            )
            .order_by(ProductModel.stock_quantity.asc())
            .all()
        )

        low_stock_items = [
            {
                "product_id": p.id,
                "title": p.title,
                "stock_quantity": p.stock_quantity,
                "unit_price_paise": p.unit_price_paise,
                "supplier_company": p.supplier.company_name if p.supplier else "",
            }
            for p in low_stock_products
        ]

        return {
            "order_count": {
                "total": total_order_count,
                "by_status": status_breakdown,
            },
            "total_revenue_paise": int(revenue_sum),
            "low_stock_items": low_stock_items,
            "low_stock_count": len(low_stock_items),
        }

    # -------------------------------------------------------------------------
    # 6. Audit Logs & Flagged Changes
    # -------------------------------------------------------------------------
    @staticmethod
    def list_audit_logs(
        entity_type: Optional[str] = None,
        needs_review: Optional[bool] = None,
        action: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[AuditLogModel], int]:
        """List and filter audit trail logs."""
        query = db.session.query(AuditLogModel)

        if entity_type:
            query = query.filter(AuditLogModel.entity_type == entity_type.strip().lower())
        if needs_review is not None:
            query = query.filter(AuditLogModel.needs_review.is_(needs_review))
        if action:
            query = query.filter(AuditLogModel.action == action.strip().lower())

        total = query.count()
        logs = (
            query.order_by(AuditLogModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return logs, total

    @staticmethod
    def list_flagged_price_changes(
        page: int = 1, limit: int = 20
    ) -> Tuple[List[AuditLogModel], int]:
        """List price mutations flagged for review (shifts >= 50%)."""
        query = db.session.query(AuditLogModel).filter(
            AuditLogModel.needs_review.is_(True),
            AuditLogModel.entity_type == "product",
        )
        total = query.count()
        flagged_logs = (
            query.order_by(AuditLogModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return flagged_logs, total

    @staticmethod
    def review_audit_log(
        admin_id: int, log_id: int, needs_review: bool, review_note: Optional[str] = None
    ) -> AuditLogModel:
        """Acknowledge or update review state of an audit log entry."""
        log_entry = db.session.query(AuditLogModel).filter_by(id=log_id).first()
        if not log_entry:
            raise AppException(
                message="Audit log entry not found.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        log_entry.needs_review = needs_review
        meta = dict(log_entry.metadata_json or {})
        meta["reviewed_by"] = admin_id
        meta["reviewed_at"] = datetime.now(timezone.utc).isoformat()
        if review_note:
            meta["review_note"] = review_note
        log_entry.metadata_json = meta
        db.session.commit()

        AuditService.record_action(
            admin_id=admin_id,
            action="audit_log_review",
            entity_type="audit_log",
            entity_id=log_id,
            metadata={"needs_review": needs_review, "review_note": review_note},
        )
        return log_entry

    # -------------------------------------------------------------------------
    # 7. Error Logs Inspection
    # -------------------------------------------------------------------------
    @staticmethod
    def list_error_logs(
        error_code: Optional[str] = None,
        status_code: Optional[int] = None,
        endpoint: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[ErrorLogModel], int]:
        """List and filter runtime and checkout error logs."""
        query = db.session.query(ErrorLogModel)

        if error_code:
            query = query.filter(ErrorLogModel.error_code == error_code.strip().lower())
        if status_code is not None:
            query = query.filter(ErrorLogModel.status_code == status_code)
        if endpoint:
            query = query.filter(ErrorLogModel.endpoint.ilike(f"%{endpoint.strip()}%"))

        total = query.count()
        logs = (
            query.order_by(ErrorLogModel.created_at.desc())
            .offset((page - 1) * limit)
            .limit(limit)
            .all()
        )
        return logs, total
