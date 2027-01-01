"""Integration test for Flask CLI create-admin command."""

import bcrypt

from app.extensions import db
from app.models.audit_log_model import AuditLogModel
from app.models.user_model import UserModel
from cli.admin_cli import create_admin_cmd


def test_create_admin_cli_success(app, cli_runner):
    """Verify create-admin provisions user and writes audit log."""
    result = cli_runner.invoke(
        create_admin_cmd,
        [
            "--email",
            "cli_admin@example.com",
            "--password",
            "StrongAdminPass123!",
            "--name",
            "Super Admin",
        ],
    )

    assert result.exit_code == 0
    assert "Successfully created admin user: cli_admin@example.com" in result.output

    with app.app_context():
        user = db.session.query(UserModel).filter_by(email="cli_admin@example.com").first()
        assert user is not None
        assert user.role == "admin"
        assert user.full_name == "Super Admin"
        assert user.is_active is True
        # Verify bcrypt password check
        assert bcrypt.checkpw(
            "StrongAdminPass123!".encode("utf-8"), user.password_hash.encode("utf-8")
        )

        # Verify audit log entry
        audit = (
            db.session.query(AuditLogModel)
            .filter_by(entity_id=user.id, action="admin_created_via_cli")
            .first()
        )
        assert audit is not None
        assert audit.user_id == user.id
        assert audit.metadata_json["channel"] == "CLI"


def test_create_admin_cli_duplicate_email(app, cli_runner):
    """Verify create-admin rejects duplicate email."""
    # First creation
    cli_runner.invoke(
        create_admin_cmd,
        [
            "--email",
            "duplicate@example.com",
            "--password",
            "StrongAdminPass123!",
            "--name",
            "Admin 1",
        ],
    )

    # Second creation with same email
    result = cli_runner.invoke(
        create_admin_cmd,
        [
            "--email",
            "duplicate@example.com",
            "--password",
            "StrongAdminPass123!",
            "--name",
            "Admin 2",
        ],
    )

    assert "already exists" in result.output
