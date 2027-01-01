"""Supplier product presentation serializers."""

from typing import Any, Dict, List

from app.models.product_model import ProductModel


def serialize_supplier_product(product: ProductModel) -> Dict[str, Any]:
    """Serialize product model for supplier dashboard."""
    return {
        "id": product.id,
        "title": product.title,
        "description": product.description,
        "image_url": product.image_url,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else None,
        "unit_price_paise": product.unit_price_paise,
        "stock_quantity": product.stock_quantity,
        "is_active": product.is_active,
        "is_deleted": product.is_deleted,
        "created_at": product.created_at.isoformat() if product.created_at else None,
        "updated_at": product.updated_at.isoformat() if product.updated_at else None,
    }


def render_supplier_product_created(product: ProductModel) -> Dict[str, Any]:
    """Format response for product creation."""
    return {
        "success": True,
        "data": serialize_supplier_product(product),
        "message": "Product listed successfully.",
    }


def render_supplier_product_updated(product: ProductModel) -> Dict[str, Any]:
    """Format response for product metadata update."""
    return {
        "success": True,
        "data": serialize_supplier_product(product),
        "message": "Product updated successfully.",
    }


def render_price_updated(
    product: ProductModel,
    old_price_paise: int,
    percent_change: float,
    audit_flagged: bool,
) -> Dict[str, Any]:
    """Format response for price mutation with audit alert indicator."""
    return {
        "success": True,
        "data": {
            "product_id": product.id,
            "old_unit_price_paise": old_price_paise,
            "new_unit_price_paise": product.unit_price_paise,
            "percent_change": round(percent_change, 2),
            "audit_flagged": audit_flagged,
        },
        "message": "Product price updated successfully.",
    }


def render_supplier_product_list(
    products: List[ProductModel],
    page: int,
    limit: int,
    total: int,
) -> Dict[str, Any]:
    """Format paginated list of supplier products."""
    total_pages = max(1, (total + limit - 1) // limit) if limit > 0 else 1
    return {
        "success": True,
        "data": [serialize_supplier_product(p) for p in products],
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages,
        },
    }
