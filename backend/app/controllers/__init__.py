"""Controllers package registry."""

from app.controllers.auth_controller import auth_bp
from app.controllers.health_controller import health_bp
from app.controllers.product_controller import catalog_bp
from app.controllers.sample_guarded_controller import guarded_bp
from app.controllers.supplier_controller import supplier_bp

__all__ = ["health_bp", "auth_bp", "guarded_bp", "catalog_bp", "supplier_bp"]
