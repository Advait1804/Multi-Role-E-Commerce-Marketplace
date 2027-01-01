"""Health check controller."""

from flask import Blueprint, jsonify
from sqlalchemy import text

from app.extensions import db

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint probing service and database readiness."""
    try:
        db.session.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"disconnected: {e}"
        return (
            jsonify(
                {
                    "success": False,
                    "error": {
                        "code": "database_unavailable",
                        "message": "Database connection check failed",
                        "details": {"database": db_status},
                    },
                }
            ),
            503,
        )

    return (
        jsonify(
            {
                "success": True,
                "data": {
                    "status": "healthy",
                    "database": db_status,
                },
                "message": "Service is operational",
            }
        ),
        200,
    )
