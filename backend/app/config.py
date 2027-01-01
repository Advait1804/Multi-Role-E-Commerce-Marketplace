"""Application configuration classes loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Ensure .env is loaded from backend directory
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class BaseConfig:
    """Base configuration shared across environments."""

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-multi-role-electronics-2026")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-jwt-secret-key-multi-role-electronics-2026")
    PRICE_CHANGE_ALERT_PERCENT = float(os.getenv("PRICE_CHANGE_ALERT_PERCENT", "50.0"))

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True,
    }

    @classmethod
    def build_db_uri(cls, db_name: str) -> str:
        """Construct a MySQL connection URI using PyMySQL."""
        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")
        host = os.getenv("DB_HOST", "127.0.0.1")
        port = os.getenv("DB_PORT", "3306")

        # Format password properly if empty vs populated
        auth = f"{user}:{password}" if password else user
        return f"mysql+pymysql://{auth}@{host}:{port}/{db_name}?charset=utf8mb4"


class DevelopmentConfig(BaseConfig):
    """Configuration for local development."""

    DEBUG = True
    ENV = "development"
    DB_NAME = os.getenv("DB_NAME", "electronics_dev")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'electronics_dev.db'}" if not os.getenv("DB_USER") or os.getenv("USE_SQLITE", "false").lower() == "true" else BaseConfig.build_db_uri(DB_NAME)
    )
    SQLALCHEMY_ECHO = False
    if "sqlite" in SQLALCHEMY_DATABASE_URI:
        SQLALCHEMY_ENGINE_OPTIONS = {
            "connect_args": {"timeout": 30},
        }


class TestingConfig(BaseConfig):
    """Configuration for automated test suite."""

    TESTING = True
    DEBUG = True
    ENV = "testing"
    RATELIMIT_DISABLED = False
    DB_NAME = os.getenv("TEST_DB_NAME", "electronics_test")
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", BaseConfig.build_db_uri(DB_NAME))
    SQLALCHEMY_ECHO = False
    if "sqlite" in SQLALCHEMY_DATABASE_URI:
        SQLALCHEMY_ENGINE_OPTIONS = {
            "connect_args": {"timeout": 30},
        }


class ProductionConfig(BaseConfig):
    """Configuration for production deployment."""

    DEBUG = False
    ENV = "production"
    DB_NAME = os.getenv("DB_NAME", "electronics_prod")
    SQLALCHEMY_DATABASE_URI = BaseConfig.build_db_uri(DB_NAME)


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
