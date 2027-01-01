"""Public catalog presentation serializers."""

from typing import Any, Dict, List

from app.models.category_model import CategoryModel
from app.models.product_model import ProductModel


def serialize_catalog_product(product: ProductModel) -> Dict[str, Any]:
    """Serialize product for public storefront consumption."""
    return {
        "id": product.id,
        "title": product.title,
        "description": product.description,
        "image_url": product.image_url,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else None,
        "supplier_company_name": product.supplier.company_name if product.supplier else None,
        "unit_price_paise": product.unit_price_paise,
        "stock_quantity": product.stock_quantity,
        "is_in_stock": product.stock_quantity > 0,
    }


def serialize_category(category: CategoryModel) -> Dict[str, Any]:
    """Serialize category for public navigation."""
    return {
        "id": category.id,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
    }


def render_catalog_list(
    products: List[ProductModel],
    page: int,
    limit: int,
    total: int,
) -> Dict[str, Any]:
    """Format public paginated catalog response."""
    total_pages = max(1, (total + limit - 1) // limit) if limit > 0 else 1
    return {
        "success": True,
        "data": [serialize_catalog_product(p) for p in products],
        "meta": {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages,
        },
    }


def render_product_detail(product: ProductModel) -> Dict[str, Any]:
    """Format detailed view of a single product."""
    return {
        "success": True,
        "data": serialize_catalog_product(product),
    }


def render_category_list(categories: List[CategoryModel]) -> Dict[str, Any]:
    """Format list of active categories."""
    return {
        "success": True,
        "data": [serialize_category(c) for c in categories],
    }
