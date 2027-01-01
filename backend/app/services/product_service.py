"""Public product catalog service for storefront browsing, full-text search, and category listing."""

from typing import List, Optional, Tuple

from sqlalchemy import or_

from app.middleware.error_handler import AppException
from app.models.category_model import CategoryModel
from app.models.product_model import ProductModel
from app.models.supplier_profile_model import SupplierProfileModel
from app.utils.constants import ErrorCode, SupplierStatus


class ProductService:
    """Service providing search, category filtering, and product detail views for customers and public users."""

    @staticmethod
    def list_catalog_products(
        category_id: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 20,
    ) -> Tuple[List[ProductModel], int]:
        """Retrieve paginated catalog items that are active, non-deleted, and from approved suppliers."""
        # Sanitize pagination parameters
        page = max(1, page)
        limit = max(1, min(limit, 100))

        query = ProductModel.query.join(
            SupplierProfileModel, ProductModel.supplier_id == SupplierProfileModel.id
        ).filter(
            ProductModel.is_deleted.is_(False),
            ProductModel.is_active.is_(True),
            SupplierProfileModel.status == SupplierStatus.APPROVED.value,
        )

        # Filter by category
        if category_id:
            query = query.filter(ProductModel.category_id == category_id)

        # Filter by search keyword
        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    ProductModel.title.ilike(term),
                    ProductModel.description.ilike(term),
                )
            )

        total = query.count()
        offset = (page - 1) * limit
        products = query.order_by(ProductModel.created_at.desc()).offset(offset).limit(limit).all()
        return products, total

    @staticmethod
    def get_product_detail(product_id: int) -> ProductModel:
        """Fetch active product details from an approved supplier."""
        product = (
            ProductModel.query.join(
                SupplierProfileModel, ProductModel.supplier_id == SupplierProfileModel.id
            )
            .filter(
                ProductModel.id == product_id,
                ProductModel.is_deleted.is_(False),
                ProductModel.is_active.is_(True),
                SupplierProfileModel.status == SupplierStatus.APPROVED.value,
            )
            .first()
        )

        if not product:
            raise AppException(
                message="Product not found or unavailable.",
                code=ErrorCode.NOT_FOUND.value,
                status_code=404,
            )

        return product

    @staticmethod
    def list_categories() -> List[CategoryModel]:
        """Retrieve all active categories."""
        return (
            CategoryModel.query.filter_by(is_active=True).order_by(CategoryModel.name.asc()).all()
        )
