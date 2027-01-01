"""User entity model."""

from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.constants import UserRole


class UserModel(db.Model):
    """User account model supporting customer, supplier, and admin roles."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum("customer", "supplier", "admin", name="user_role_enum"),
        nullable=False,
        default=UserRole.CUSTOMER.value,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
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
    supplier_profile = relationship(
        "SupplierProfileModel",
        back_populates="user",
        uselist=False,
        foreign_keys="SupplierProfileModel.user_id",
    )
    cart = relationship(
        "CartModel", back_populates="customer", uselist=False, cascade="all, delete-orphan"
    )
    orders = relationship("OrderModel", back_populates="customer")
    audit_logs = relationship(
        "AuditLogModel", back_populates="user", foreign_keys="AuditLogModel.user_id"
    )
    price_changes = relationship(
        "PriceHistoryModel", back_populates="changer", foreign_keys="PriceHistoryModel.changed_by"
    )

    def __repr__(self) -> str:
        return f"<UserModel id={self.id} email='{self.email}' role='{self.role}'>"
