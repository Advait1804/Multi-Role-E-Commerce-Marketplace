"""Views package registry."""

from app.views.auth_view import (
    render_login_response,
    render_registration_response,
    render_token_refresh_response,
    render_user_me_response,
    serialize_user_profile,
)
from app.views.product_view import (
    render_catalog_list,
    render_category_list,
    render_product_detail,
    serialize_catalog_product,
    serialize_category,
)
from app.views.supplier_product_view import (
    render_price_updated,
    render_supplier_product_created,
    render_supplier_product_list,
    render_supplier_product_updated,
    serialize_supplier_product,
)

__all__ = [
    "serialize_user_profile",
    "render_registration_response",
    "render_login_response",
    "render_token_refresh_response",
    "render_user_me_response",
    "serialize_catalog_product",
    "serialize_category",
    "render_catalog_list",
    "render_product_detail",
    "render_category_list",
    "serialize_supplier_product",
    "render_supplier_product_created",
    "render_supplier_product_updated",
    "render_price_updated",
    "render_supplier_product_list",
]
