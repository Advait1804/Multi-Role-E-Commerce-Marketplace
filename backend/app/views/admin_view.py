"""Admin presentation serialization views adhering to CONVENTIONS.md envelopes."""

from typing import Any, Dict, List

from flask import jsonify

from app.models.audit_log_model import AuditLogModel
from app.models.error_log_model import ErrorLogModel
from app.models.order_model import OrderModel
from app.models.price_history_model import PriceHistoryModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.models.user_model import UserModel


class AdminView:
    """View rendering admin governance envelopes."""

    @staticmethod
    def render_user_list(users: List[UserModel], page: int, limit: int, total: int):
        data = [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200

    @staticmethod
    def render_user_updated(user: UserModel, message: str = "User updated successfully."):
        return jsonify(
            {
                "success": True,
                "data": {
                    "id": user.id,
                    "email": user.email,
                    "full_name": user.full_name,
                    "role": user.role,
                    "is_active": user.is_active,
                },
                "message": message,
            }
        ), 200

    @staticmethod
    def render_supplier_list(suppliers: List[SupplierProfileModel], page: int, limit: int, total: int):
        data = [
            {
                "supplier_profile_id": s.id,
                "user_id": s.user_id,
                "company_name": s.company_name,
                "tax_id": s.tax_id,
                "status": s.status,
                "applicant_name": s.user.full_name if s.user else "",
                "applicant_email": s.user.email if s.user else "",
                "approved_by": s.approved_by,
                "approved_at": s.approved_at.isoformat() if s.approved_at else None,
                "created_at": s.created_at.isoformat(),
            }
            for s in suppliers
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200

    @staticmethod
    def render_supplier_status_updated(supplier: SupplierProfileModel, message: str = "Supplier status updated."):
        return jsonify(
            {
                "success": True,
                "data": {
                    "supplier_profile_id": supplier.id,
                    "status": supplier.status,
                    "approved_by": supplier.approved_by,
                    "approved_at": supplier.approved_at.isoformat() if supplier.approved_at else None,
                },
                "message": message,
            }
        ), 200

    @staticmethod
    def render_product_list(products: List[ProductModel], page: int, limit: int, total: int):
        data = [
            {
                "id": p.id,
                "title": p.title,
                "description": p.description,
                "image_url": p.image_url,
                "category_id": p.category_id,
                "category_name": p.category.name if p.category else "",
                "supplier_id": p.supplier_id,
                "supplier_company": p.supplier.company_name if p.supplier else "",
                "unit_price_paise": p.unit_price_paise,
                "stock_quantity": p.stock_quantity,
                "is_active": p.is_active,
                "is_deleted": p.is_deleted,
                "created_at": p.created_at.isoformat(),
            }
            for p in products
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200

    @staticmethod
    def render_product_updated(product: ProductModel, message: str = "Product updated."):
        return jsonify(
            {
                "success": True,
                "data": {
                    "id": product.id,
                    "title": product.title,
                    "description": product.description,
                    "image_url": product.image_url,
                    "category_id": product.category_id,
                    "category_name": product.category.name if product.category else "",
                    "is_active": product.is_active,
                    "is_deleted": product.is_deleted,
                    "stock_quantity": product.stock_quantity,
                },
                "message": message,
            }
        ), 200

    @staticmethod
    def render_price_history(product_id: int, history: List[PriceHistoryModel]):
        data = [
            {
                "id": h.id,
                "product_id": h.product_id,
                "old_price_paise": h.old_price_paise,
                "new_price_paise": h.new_price_paise,
                "changed_by": h.changed_by,
                "changed_at": h.changed_at.isoformat(),
            }
            for h in history
        ]
        return jsonify({"success": True, "data": data}), 200

    @staticmethod
    def render_order_list(orders: List[OrderModel], page: int, limit: int, total: int):
        data = [
            {
                "order_id": o.id,
                "customer_id": o.customer_id,
                "customer_email": o.customer.email if o.customer else "",
                "status": o.status,
                "total_amount_paise": o.total_amount_paise,
                "item_count": sum(i.quantity for i in o.items),
                "created_at": o.created_at.isoformat(),
            }
            for o in orders
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200

    @staticmethod
    def render_dashboard(stats: Dict[str, Any]):
        return jsonify({"success": True, "data": stats}), 200

    @staticmethod
    def render_audit_logs(logs: List[AuditLogModel], page: int, limit: int, total: int):
        data = [
            {
                "id": entry.id,
                "user_id": entry.user_id,
                "action": entry.action,
                "entity_type": entry.entity_type,
                "entity_id": entry.entity_id,
                "needs_review": entry.needs_review,
                "metadata": entry.metadata_json or {},
                "created_at": entry.created_at.isoformat(),
            }
            for entry in logs
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200

    @staticmethod
    def render_flagged_prices(logs: List[AuditLogModel], page: int, limit: int, total: int):
        data = [
            {
                "audit_log_id": entry.id,
                "product_id": entry.entity_id,
                "action": entry.action,
                "needs_review": entry.needs_review,
                "metadata": entry.metadata_json or {},
                "created_at": entry.created_at.isoformat(),
            }
            for entry in logs
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200

    @staticmethod
    def render_error_logs(logs: List[ErrorLogModel], page: int, limit: int, total: int):
        data = [
            {
                "id": e.id,
                "request_id": e.request_id,
                "endpoint": e.endpoint,
                "method": e.method,
                "status_code": e.status_code,
                "error_code": e.error_code,
                "error_message": e.error_message,
                "stack_trace": e.stack_trace,
                "user_id": e.user_id,
                "created_at": e.created_at.isoformat(),
            }
            for e in logs
        ]
        return jsonify(
            {
                "success": True,
                "data": data,
                "meta": {"page": page, "limit": limit, "total": total},
            }
        ), 200
