"""Payment entity model."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, BigInteger, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.constants import PaymentStatus


class PaymentModel(db.Model):
    """Payment transaction settlement record for orders."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    order_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("orders.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    transaction_reference: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default="mock_gateway")
    status: Mapped[str] = mapped_column(
        Enum("initiated", "success", "failed", "refunded", name="payment_status_enum"),
        nullable=False,
        default=PaymentStatus.INITIATED.value,
        index=True,
    )
    amount_paise: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        nullable=False,
    )
    payment_method: Mapped[str] = mapped_column(String(50), nullable=False, default="card")
    gateway_response: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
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
    order = relationship("OrderModel", back_populates="payment")

    def __repr__(self) -> str:
        return (
            f"<PaymentModel id={self.id} order_id={self.order_id} "
            f"status='{self.status}' tx='{self.transaction_reference}'>"
        )
