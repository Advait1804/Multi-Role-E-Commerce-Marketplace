"""Flask application factory."""

import os

from flask import Flask

# Import all models to ensure metadata registration
import app.models  # noqa: F401
from app.config import config_by_name
from app.controllers.admin_controller import admin_bp
from app.controllers.auth_controller import auth_bp
from app.controllers.cart_controller import cart_bp
from app.controllers.checkout_controller import checkout_bp
from app.controllers.health_controller import health_bp
from app.controllers.product_controller import catalog_bp
from app.controllers.sample_guarded_controller import guarded_bp
from app.controllers.supplier_controller import supplier_bp
from app.extensions import db, migrate
from app.middleware.error_handler import register_error_handlers
from cli.admin_cli import admin_cli_group, create_admin_cmd


def create_app(config_name: str | None = None, config_override: dict | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    config_class = config_by_name.get(config_name, config_by_name["default"])
    app.config.from_object(config_class)
    if config_override:
        app.config.update(config_override)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Register error handlers
    register_error_handlers(app)

    # Register blueprints
    app.register_blueprint(health_bp, url_prefix="/api/v1")
    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth")
    app.register_blueprint(catalog_bp, url_prefix="/api/v1")
    app.register_blueprint(cart_bp, url_prefix="/api/v1/cart")
    app.register_blueprint(checkout_bp, url_prefix="/api/v1/orders")
    app.register_blueprint(admin_bp, url_prefix="/api/v1/admin")
    app.register_blueprint(supplier_bp, url_prefix="/api/v1/supplier")
    app.register_blueprint(guarded_bp, url_prefix="/api/v1")

    # Register CLI commands
    app.cli.add_command(create_admin_cmd)
    app.cli.add_command(admin_cli_group)

    return app
