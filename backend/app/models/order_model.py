"""Order entity model."""

from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Enum, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.constants import OrderStatus


class OrderModel(db.Model):
    """Placed order model. Total amount is stored in integer paise."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    customer_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        Enum("pending", "paid", "cancelled", "fulfilled", name="order_status_enum"),
        nullable=False,
        default=OrderStatus.PENDING.value,
        index=True,
    )
    total_amount_paise: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("idx_orders_customer_date", "customer_id", "created_at"),
        Index("idx_orders_status", "status"),
    )

    # Relationships
    customer = relationship("UserModel", back_populates="orders")
    items = relationship("OrderItemModel", back_populates="order", cascade="all, delete-orphan")
    payment = relationship(
        "PaymentModel", back_populates="order", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<OrderModel id={self.id} customer_id={self.customer_id} total_paise={self.total_amount_paise}>"
