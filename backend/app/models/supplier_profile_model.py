"""Supplier profile entity model."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.constants import SupplierStatus


class SupplierProfileModel(db.Model):
    """Supplier business profile extending users with role='supplier'."""

    __tablename__ = "supplier_profiles"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("users.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    tax_id: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("pending", "approved", "rejected", "suspended", name="supplier_status_enum"),
        nullable=False,
        default=SupplierStatus.PENDING.value,
        index=True,
    )
    approved_by: Mapped[Optional[int]] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    user = relationship("UserModel", back_populates="supplier_profile", foreign_keys=[user_id])
    approver = relationship("UserModel", foreign_keys=[approved_by])
    products = relationship("ProductModel", back_populates="supplier")

    def __repr__(self) -> str:
        return f"<SupplierProfileModel id={self.id} company='{self.company_name}' status='{self.status}'>"
