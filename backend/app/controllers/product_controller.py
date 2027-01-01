"""Public catalog controller providing storefront browsing, full-text search, and category listing."""

from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_from_directory

from app.services.product_service import ProductService
from app.views.product_view import (
    render_catalog_list,
    render_category_list,
    render_product_detail,
)

catalog_bp = Blueprint("catalog", __name__)


@catalog_bp.route("/uploads/<path:filename>", methods=["GET"])
def serve_uploaded_image(filename: str):
    """Serve uploaded product images."""
    upload_dir = Path(current_app.root_path).parent / "uploads"
    return send_from_directory(str(upload_dir), filename)


@catalog_bp.route("/products", methods=["GET"])
def list_products():
    """Browse public product catalog with optional category filtering and search."""
    category_id = request.args.get("category_id", type=int)
    search = request.args.get("search", type=str)
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 20, type=int)

    products, total = ProductService.list_catalog_products(
        category_id=category_id,
        search=search,
        page=page,
        limit=limit,
    )
    return jsonify(render_catalog_list(products, page, limit, total)), 200


@catalog_bp.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id: int):
    """Retrieve full product specification."""
    product = ProductService.get_product_detail(product_id=product_id)
    return jsonify(render_product_detail(product)), 200


@catalog_bp.route("/categories", methods=["GET"])
def list_categories():
    """List all active product categories."""
    categories = ProductService.list_categories()
    return jsonify(render_category_list(categories)), 200
