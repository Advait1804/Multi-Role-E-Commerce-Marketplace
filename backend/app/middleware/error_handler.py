"""Global HTTP and application error handlers returning standard error envelopes."""

import traceback
import uuid

from flask import Flask, current_app, g, jsonify, request
from werkzeug.exceptions import HTTPException

from app.extensions import db
from app.models.error_log_model import ErrorLogModel
from app.utils.constants import ErrorCode


class AppException(Exception):
    """Base application exception for business logic errors."""

    def __init__(
        self,
        message: str,
        code: str = ErrorCode.BAD_REQUEST.value,
        status_code: int = 400,
        details: dict | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}


def build_error_response(code: str, message: str, status_code: int, details: dict | None = None):
    """Build a standard JSON error envelope."""
    payload = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
        },
    }
    return jsonify(payload), status_code


def register_error_handlers(app: Flask) -> None:
    """Register application-wide error handlers on the Flask app."""

    @app.errorhandler(AppException)
    def handle_app_exception(err: AppException):
        return build_error_response(
            code=err.code,
            message=err.message,
            status_code=err.status_code,
            details=err.details,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        # Map common HTTP status codes to convention error codes
        code_mapping = {
            400: ErrorCode.BAD_REQUEST.value,
            401: ErrorCode.UNAUTHORIZED.value,
            403: ErrorCode.FORBIDDEN.value,
            404: ErrorCode.NOT_FOUND.value,
            409: ErrorCode.CONFLICT.value,
            422: ErrorCode.VALIDATION_ERROR.value,
        }
        code = code_mapping.get(err.code, "http_error")
        message = err.description or err.name
        return build_error_response(code=code, message=message, status_code=err.code or 500)

    @app.errorhandler(Exception)
    def handle_unhandled_exception(err: Exception):
        # Generate or retrieve tracking request ID
        request_id = getattr(g, "request_id", None) or f"REQ-{uuid.uuid4().hex[:12]}"
        tb = traceback.format_exc()
        current_app.logger.error(f"[{request_id}] Unhandled Exception: {err}\n{tb}")

        # Attempt to record into error_logs table safely
        try:
            user_id = getattr(getattr(g, "current_user", None), "id", None)
            log_entry = ErrorLogModel(
                request_id=request_id,
                endpoint=request.path,
                method=request.method,
                status_code=500,
                error_code=ErrorCode.INTERNAL_SERVER_ERROR.value,
                error_message=str(err),
                stack_trace=tb,
                user_id=user_id,
            )
            db.session.add(log_entry)
            db.session.commit()
        except Exception as db_err:
            db.session.rollback()
            current_app.logger.error(f"Failed to log error to database: {db_err}")

        return build_error_response(
            code=ErrorCode.INTERNAL_SERVER_ERROR.value,
            message="An unexpected internal server error occurred. Please contact support.",
            status_code=500,
            details={"request_id": request_id},
        )
