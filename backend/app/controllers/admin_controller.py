"""Admin controller handling platform governance, dashboard, and log inspection."""

from flask import Blueprint, g, request

from app.middleware.role_guard import role_required
from app.services.admin_service import AdminService
from app.views.admin_view import AdminView

admin_bp = Blueprint("admin", __name__)


# -----------------------------------------------------------------------------
# 1. User Management
# -----------------------------------------------------------------------------
@admin_bp.route("/users", methods=["GET"])
@role_required("admin")
def list_users():
    """List and search all users with role and status filtering."""
    search = request.args.get("search")
    role = request.args.get("role")
    is_active = request.args.get("is_active", type=lambda v: v.lower() == "true" if v else None)
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    users, total = AdminService.list_users(
        search=search, role=role, is_active=is_active, page=page, limit=limit
    )
    return AdminView.render_user_list(users, page=page, limit=limit, total=total)


@admin_bp.route("/users/<int:user_id>/status", methods=["PUT"])
@role_required("admin")
def update_user_status(user_id: int):
    """Activate or deactivate a user account."""
    payload = request.get_json(silent=True) or {}
    is_active = payload.get("is_active", True)
    user = AdminService.update_user_status(
        admin_id=g.current_user.id, user_id=user_id, is_active=bool(is_active)
    )
    msg = "User activated." if is_active else "User deactivated."
    return AdminView.render_user_updated(user, message=msg)


# -----------------------------------------------------------------------------
# 2. Supplier Management & Approval
# -----------------------------------------------------------------------------
@admin_bp.route("/suppliers", methods=["GET"])
@role_required("admin")
def list_suppliers():
    """List and filter supplier applications."""
    search = request.args.get("search")
    status = request.args.get("status")
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    suppliers, total = AdminService.list_suppliers(
        search=search, status=status, page=page, limit=limit
    )
    return AdminView.render_supplier_list(suppliers, page=page, limit=limit, total=total)


@admin_bp.route("/suppliers/<int:supplier_id>/approval", methods=["PUT"])
@role_required("admin")
def update_supplier_status(supplier_id: int):
    """Approve, reject, or suspend a supplier."""
    payload = request.get_json(silent=True) or {}
    status = payload.get("status", "approved")
    supplier = AdminService.update_supplier_status(
        admin_id=g.current_user.id, supplier_id=supplier_id, status=status
    )
    return AdminView.render_supplier_status_updated(supplier, message=f"Supplier {status}.")


# -----------------------------------------------------------------------------
# 3. Product Governance & Price History
# -----------------------------------------------------------------------------
@admin_bp.route("/products", methods=["GET"])
@role_required("admin")
def list_products():
    """List and monitor all products on the platform."""
    search = request.args.get("search")
    supplier_id = request.args.get("supplier_id", type=int)
    category_id = request.args.get("category_id", type=int)
    is_active = request.args.get("is_active", type=lambda v: v.lower() == "true" if v else None)
    is_deleted = request.args.get("is_deleted", type=lambda v: v.lower() == "true" if v else None)
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    products, total = AdminService.list_products(
        search=search,
        supplier_id=supplier_id,
        category_id=category_id,
        is_active=is_active,
        is_deleted=is_deleted,
        page=page,
        limit=limit,
    )
    return AdminView.render_product_list(products, page=page, limit=limit, total=total)


@admin_bp.route("/products/<int:product_id>/status", methods=["PUT"])
@role_required("admin")
def update_product_status(product_id: int):
    """Activate or deactivate a product listing."""
    payload = request.get_json(silent=True) or {}
    is_active = payload.get("is_active", True)
    product = AdminService.update_product_status(
        admin_id=g.current_user.id, product_id=product_id, is_active=bool(is_active)
    )
    msg = "Product activated." if is_active else "Product deactivated."
    return AdminView.render_product_updated(product, message=msg)


@admin_bp.route("/products/<int:product_id>", methods=["PUT"])
@role_required("admin")
def update_product_details(product_id: int):
    """Update product category, title, description, or active state for moderation."""
    payload = request.get_json(silent=True) or {}
    product = AdminService.update_product_details(
        admin_id=g.current_user.id, product_id=product_id, raw_data=payload
    )
    return AdminView.render_product_updated(product, message="Product moderation details updated.")


@admin_bp.route("/products/<int:product_id>", methods=["DELETE"])
@role_required("admin")
def delete_product(product_id: int):
    """Soft-delete any product across the marketplace."""
    product = AdminService.delete_product(admin_id=g.current_user.id, product_id=product_id)
    return AdminView.render_product_updated(
        product, message="Product soft-deleted by administrator."
    )


@admin_bp.route("/products/<int:product_id>/price-history", methods=["GET"])
@role_required("admin")
def get_product_price_history(product_id: int):
    """Retrieve full chronological price history for a specific product."""
    history = AdminService.get_product_price_history(product_id=product_id)
    return AdminView.render_price_history(product_id=product_id, history=history)


# -----------------------------------------------------------------------------
# 4. Order Monitoring
# -----------------------------------------------------------------------------
@admin_bp.route("/orders", methods=["GET"])
@role_required("admin")
def list_orders():
    """List and filter orders across all platform users."""
    status = request.args.get("status")
    customer_id = request.args.get("customer_id", type=int)
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    orders, total = AdminService.list_orders(
        status=status, customer_id=customer_id, page=page, limit=limit
    )
    return AdminView.render_order_list(orders, page=page, limit=limit, total=total)


# -----------------------------------------------------------------------------
# 5. Dashboard KPIs & Analytics
# -----------------------------------------------------------------------------
@admin_bp.route("/dashboard", methods=["GET"])
@role_required("admin")
def get_dashboard():
    """Retrieve platform analytics: order counts, revenue, and low-stock items."""
    threshold = request.args.get("low_stock_threshold", 5, type=int)
    stats = AdminService.get_dashboard_stats(low_stock_threshold=threshold)
    return AdminView.render_dashboard(stats)


# -----------------------------------------------------------------------------
# 6. Audit Logs & Flagged Price Mutations
# -----------------------------------------------------------------------------
@admin_bp.route("/audit-logs", methods=["GET"])
@role_required("admin")
def list_audit_logs():
    """List and filter operational audit logs."""
    entity_type = request.args.get("entity_type")
    needs_review = request.args.get("needs_review", type=lambda v: v.lower() == "true" if v else None)
    action = request.args.get("action")
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    logs, total = AdminService.list_audit_logs(
        entity_type=entity_type,
        needs_review=needs_review,
        action=action,
        page=page,
        limit=limit,
    )
    return AdminView.render_audit_logs(logs, page=page, limit=limit, total=total)


@admin_bp.route("/audit-logs/flagged-prices", methods=["GET"])
@role_required("admin")
def list_flagged_price_changes():
    """List price mutations flagged for review (>= 50% shift)."""
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    logs, total = AdminService.list_flagged_price_changes(page=page, limit=limit)
    return AdminView.render_flagged_prices(logs, page=page, limit=limit, total=total)


@admin_bp.route("/audit-logs/<int:log_id>/review", methods=["PUT"])
@role_required("admin")
def review_audit_log(log_id: int):
    """Acknowledge or update review status of an audit log entry."""
    payload = request.get_json(silent=True) or {}
    needs_review = payload.get("needs_review", False)
    review_note = payload.get("review_note")

    AdminService.review_audit_log(
        admin_id=g.current_user.id,
        log_id=log_id,
        needs_review=bool(needs_review),
        review_note=review_note,
    )
    return {"success": True, "message": "Audit log review updated."}, 200


# -----------------------------------------------------------------------------
# 7. Error Logs Inspection
# -----------------------------------------------------------------------------
@admin_bp.route("/error-logs", methods=["GET"])
@role_required("admin")
def list_error_logs():
    """List and filter runtime and checkout error logs."""
    error_code = request.args.get("error_code")
    status_code = request.args.get("status_code", type=int)
    endpoint = request.args.get("endpoint")
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    logs, total = AdminService.list_error_logs(
        error_code=error_code,
        status_code=status_code,
        endpoint=endpoint,
        page=page,
        limit=limit,
    )
    return AdminView.render_error_logs(logs, page=page, limit=limit, total=total)
