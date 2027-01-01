"""Supplier controller handling product creation, updates, pricing mutations, and soft deletions."""

import uuid
from pathlib import Path

from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.utils import secure_filename

from app.middleware.error_handler import AppException
from app.middleware.role_guard import role_required
from app.services.supplier_product_service import SupplierProductService
from app.utils.constants import ErrorCode
from app.views.supplier_product_view import (
    render_price_updated,
    render_supplier_product_created,
    render_supplier_product_list,
    render_supplier_product_updated,
)

supplier_bp = Blueprint("supplier", __name__)

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif", "svg"}


@supplier_bp.route("/profile", methods=["GET"])
@role_required("supplier")
def get_profile():
    """Return the authenticated supplier's business profile and approval status."""
    profile = g.current_user.supplier_profile
    if not profile:
        raise AppException(
            message="Supplier profile not found.",
            code=ErrorCode.NOT_FOUND.value,
            status_code=404,
        )
    return (
        jsonify(
            {
                "success": True,
                "data": {
                    "supplier_profile_id": profile.id,
                    "company_name": profile.company_name,
                    "tax_id": profile.tax_id,
                    "status": profile.status,
                    "approved_at": profile.approved_at.isoformat() if profile.approved_at else None,
                },
            }
        ),
        200,
    )


@supplier_bp.route("/uploads", methods=["POST"])
@role_required("supplier", require_approved_supplier=True)
def upload_product_image():
    """Upload a product photo and return its public serving URL."""
    if "file" not in request.files:
        raise AppException(
            message="No file provided in upload request.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"file": "Multipart file field 'file' is required."},
        )

    file = request.files["file"]
    if not file or not file.filename:
        raise AppException(
            message="Empty filename in upload request.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"file": "Filename cannot be empty."},
        )

    clean_name = secure_filename(file.filename)
    ext = clean_name.rsplit(".", 1)[1].lower() if "." in clean_name else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise AppException(
            message=f"Unsupported file type '.{ext}'. Allowed: png, jpg, jpeg, webp, gif, svg.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"file": "Unsupported image extension."},
        )

    upload_dir = Path(current_app.root_path).parent / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    unique_filename = f"{uuid.uuid4().hex}_{clean_name}"
    file.save(str(upload_dir / unique_filename))

    return (
        jsonify(
            {
                "success": True,
                "data": {"image_url": f"/api/v1/uploads/{unique_filename}"},
                "message": "Image uploaded successfully.",
            }
        ),
        201,
    )


@supplier_bp.route("/products", methods=["GET"])
@role_required("supplier", require_approved_supplier=True)
def list_products():
    """List all products owned by the authenticated supplier."""
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)
    products, total = SupplierProductService.list_supplier_products(
        user=g.current_user,
        page=page,
        limit=limit,
    )
    return jsonify(render_supplier_product_list(products, page, limit, total)), 200


@supplier_bp.route("/products", methods=["POST"])
@role_required("supplier", require_approved_supplier=True)
def create_product():
    """Create a new product listing."""
    payload = request.get_json(silent=True) or {}
    product = SupplierProductService.create_product(user=g.current_user, raw_data=payload)
    return jsonify(render_supplier_product_created(product)), 201


@supplier_bp.route("/products/<int:product_id>", methods=["PUT"])
@role_required("supplier", require_approved_supplier=True)
def update_product_metadata(product_id: int):
    """Update product metadata (title, description, stock, category)."""
    payload = request.get_json(silent=True) or {}
    product = SupplierProductService.update_product_metadata(
        product_id=product_id,
        user=g.current_user,
        raw_data=payload,
    )
    return jsonify(render_supplier_product_updated(product)), 200


@supplier_bp.route("/products/<int:product_id>/price", methods=["PUT"])
@role_required("supplier", require_approved_supplier=True)
def update_product_price(product_id: int):
    """Update product unit price with atomic price history and 50% threshold audit alert."""
    payload = request.get_json(silent=True) or {}
    product, old_price, percent_change, audit_flagged = SupplierProductService.update_product_price(
        product_id=product_id,
        user=g.current_user,
        raw_data=payload,
    )
    return (
        jsonify(
            render_price_updated(
                product=product,
                old_price_paise=old_price,
                percent_change=percent_change,
                audit_flagged=audit_flagged,
            )
        ),
        200,
    )


@supplier_bp.route("/products/<int:product_id>", methods=["DELETE"])
@role_required("supplier", require_approved_supplier=True)
def soft_delete_product(product_id: int):
    """Soft-delete a product listing."""
    SupplierProductService.soft_delete_product(product_id=product_id, user=g.current_user)
    return (
        jsonify(
            {
                "success": True,
                "message": "Product soft-deleted successfully.",
            }
        ),
        200,
    )
