"""Price history entity model."""

from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class PriceHistoryModel(db.Model):
    """Immutable audit log of product unit price updates."""

    __tablename__ = "price_history"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    product_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    old_price_paise: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        nullable=False,
    )
    new_price_paise: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        nullable=False,
    )
    changed_by: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        Index("idx_price_history_product_date", "product_id", "changed_at"),
        Index("idx_price_history_changer", "changed_by"),
    )

    # Relationships
    product = relationship("ProductModel", back_populates="price_history")
    changer = relationship("UserModel", back_populates="price_changes", foreign_keys=[changed_by])

    def __repr__(self) -> str:
        return (
            f"<PriceHistoryModel id={self.id} product_id={self.product_id} "
            f"old={self.old_price_paise} new={self.new_price_paise}>"
        )
