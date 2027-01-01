"""CLI module registry."""

from cli.admin_cli import admin_cli_group, create_admin_cmd

__all__ = ["admin_cli_group", "create_admin_cmd"]
