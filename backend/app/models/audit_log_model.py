"""Audit log entity model."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class AuditLogModel(db.Model):
    """Audit log entry tracking critical operational actions and price changes > 50%."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        nullable=False,
    )
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Using 'metadata_json' as attribute name mapped to column 'metadata' to avoid Model.metadata conflict
    metadata_json: Mapped[Optional[dict]] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        Index("idx_audit_logs_review", "needs_review", "created_at"),
        Index("idx_audit_logs_entity", "entity_type", "entity_id"),
        Index("idx_audit_logs_user", "user_id"),
    )

    # Relationships
    user = relationship("UserModel", back_populates="audit_logs")

    def __repr__(self) -> str:
        return (
            f"<AuditLogModel id={self.id} action='{self.action}' "
            f"entity='{self.entity_type}:{self.entity_id}' needs_review={self.needs_review}>"
        )
