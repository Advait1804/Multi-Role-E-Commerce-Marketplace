"""Authentication controller handling HTTP routing and delegating to AuthService and AuthView."""

from flask import Blueprint, g, jsonify, request

from app.middleware.auth_middleware import extract_bearer_token
from app.middleware.rate_limiter import rate_limit
from app.middleware.role_guard import login_required
from app.services.auth_service import AuthService
from app.views.auth_view import (
    render_login_response,
    render_registration_response,
    render_token_refresh_response,
    render_user_me_response,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
@rate_limit(max_requests=10, window_seconds=60)
def register():
    """Register a new customer or supplier account."""
    payload = request.get_json(silent=True) or {}
    user = AuthService.register_user(payload)
    response_body = render_registration_response(user)
    return jsonify(response_body), 201


@auth_bp.route("/login", methods=["POST"])
@rate_limit(max_requests=10, window_seconds=60)
def login():
    """Authenticate user with email and password."""
    payload = request.get_json(silent=True) or {}
    access_token, refresh_token, user = AuthService.login_user(payload)
    response_body = render_login_response(access_token, refresh_token, user)
    return jsonify(response_body), 200


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    """Obtain a new access token using a valid refresh token."""
    payload = request.get_json(silent=True) or {}
    refresh_token = payload.get("refresh_token") or extract_bearer_token()
    new_access_token, expires_in = AuthService.refresh_access_token(refresh_token)
    response_body = render_token_refresh_response(new_access_token, expires_in)
    return jsonify(response_body), 200


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Revoke active authentication token."""
    payload = request.get_json(silent=True) or {}
    token = payload.get("token") or extract_bearer_token()
    AuthService.logout(token)
    return jsonify({"success": True, "message": "Successfully logged out."}), 200


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_me():
    """Retrieve current authenticated user profile."""
    response_body = render_user_me_response(g.current_user)
    return jsonify(response_body), 200
