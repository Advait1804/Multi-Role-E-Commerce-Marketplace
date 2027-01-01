"""Services package registry."""

from app.services.auth_service import AuthService
from app.services.product_service import ProductService
from app.services.supplier_product_service import SupplierProductService

__all__ = ["AuthService", "ProductService", "SupplierProductService"]
