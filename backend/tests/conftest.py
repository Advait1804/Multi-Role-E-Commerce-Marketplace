"""Pytest configuration and fixtures."""

import os
import sys
from pathlib import Path

import pytest

# Ensure backend root is in sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Default test database to in-memory SQLite if not specified in environment
os.environ.setdefault("TEST_DATABASE_URL", "sqlite:///:memory:")

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.middleware.auth_middleware import token_blacklist  # noqa: E402
from app.middleware.rate_limiter import limiter  # noqa: E402


@pytest.fixture(scope="session")
def app():
    """Create test application configured with TestingConfig."""
    app_instance = create_app("testing")
    with app_instance.app_context():
        db.create_all()
        yield app_instance
        db.session.remove()
        db.drop_all()


@pytest.fixture(scope="function")
def client(app):
    """Test HTTP client."""
    return app.test_client()


@pytest.fixture(scope="function")
def cli_runner(app):
    """Test CLI runner."""
    return app.test_cli_runner()


@pytest.fixture(scope="function", autouse=True)
def clean_db(app):
    """Ensure clean database and cache state before each test."""
    limiter.clear()
    token_blacklist.clear()
    with app.app_context():
        db.session.rollback()
        # Clear data in reverse order of foreign key dependencies
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()
        db.session.remove()
    yield
    with app.app_context():
        db.session.rollback()
        db.session.remove()
    limiter.clear()
    token_blacklist.clear()
