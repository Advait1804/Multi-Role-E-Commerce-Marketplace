"""Product entity model."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db


class ProductModel(db.Model):
    """Electronic goods product model owned by a supplier.

    Unit price is stored strictly in integer paise (e.g. 20000 paise = Rs 200.00).
    Soft delete only (is_deleted = True).
    """

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    supplier_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("supplier_profiles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    category_id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    unit_price_paise: Mapped[int] = mapped_column(
        BigInteger().with_variant(BigInteger, "mysql"),
        nullable=False,
    )
    stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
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
        Index("idx_products_supplier", "supplier_id", "is_deleted"),
        Index("idx_products_category", "category_id", "is_active", "is_deleted"),
        Index("idx_products_price", "unit_price_paise"),
    )

    # Relationships
    supplier = relationship("SupplierProfileModel", back_populates="products")
    category = relationship("CategoryModel", back_populates="products")
    price_history = relationship(
        "PriceHistoryModel", back_populates="product", cascade="all, delete-orphan"
    )
    cart_items = relationship("CartItemModel", back_populates="product")
    order_items = relationship("OrderItemModel", back_populates="product")

    def __repr__(self) -> str:
        return f"<ProductModel id={self.id} title='{self.title}' unit_price_paise={self.unit_price_paise}>"
