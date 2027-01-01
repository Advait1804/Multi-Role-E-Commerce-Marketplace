"""Admin management CLI commands."""

import bcrypt
import click
from flask.cli import AppGroup

from app.extensions import db
from app.models.audit_log_model import AuditLogModel
from app.models.user_model import UserModel
from app.utils.constants import UserRole

admin_cli_group = AppGroup("admin", help="Administrative operations.")


def _create_admin_logic(email: str, password: str, name: str) -> None:
    """Core logic to provision an administrator user and audit record."""
    if not email or "@" not in email:
        click.echo(click.style("Error: A valid email address is required.", fg="red"))
        return

    if not password or len(password) < 8:
        click.echo(click.style("Error: Password must be at least 8 characters long.", fg="red"))
        return

    # Check for duplicate email
    existing_user = db.session.query(UserModel).filter_by(email=email.strip().lower()).first()
    if existing_user:
        click.echo(click.style(f"Error: User with email '{email}' already exists.", fg="red"))
        return

    # Hash password with bcrypt
    password_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=12)
    hashed_password = bcrypt.hashpw(password_bytes, salt).decode("utf-8")

    # Create admin user record
    admin_user = UserModel(
        email=email.strip().lower(),
        password_hash=hashed_password,
        full_name=name.strip() if name else "System Admin",
        role=UserRole.ADMIN.value,
        is_active=True,
    )
    db.session.add(admin_user)
    db.session.flush()  # Populates admin_user.id

    # Create immutable audit log entry
    audit_entry = AuditLogModel(
        user_id=admin_user.id,
        action="admin_created_via_cli",
        entity_type="user",
        entity_id=admin_user.id,
        needs_review=False,
        metadata_json={
            "email": admin_user.email,
            "full_name": admin_user.full_name,
            "channel": "CLI",
        },
    )
    db.session.add(audit_entry)
    db.session.commit()

    click.echo(
        click.style(
            f"Successfully created admin user: {admin_user.email} (ID: {admin_user.id})",
            fg="green",
        )
    )


@click.command("create-admin", help="Create a new administrator user.")
@click.option("--email", prompt="Admin Email", help="Email for the admin account.")
@click.option(
    "--password",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Password for the admin account.",
)
@click.option("--name", prompt="Admin Full Name", default="System Admin", help="Full name.")
def create_admin_cmd(email: str, password: str, name: str):
    """Standalone create-admin command."""
    _create_admin_logic(email, password, name)


@admin_cli_group.command("create-admin", help="Create a new administrator user.")
@click.option("--email", prompt="Admin Email", help="Email for the admin account.")
@click.option(
    "--password",
    prompt=True,
    hide_input=True,
    confirmation_prompt=True,
    help="Password for the admin account.",
)
@click.option("--name", prompt="Admin Full Name", default="System Admin", help="Full name.")
def admin_group_create_admin_cmd(email: str, password: str, name: str):
    """Grouped admin:create-admin command."""
    _create_admin_logic(email, password, name)
