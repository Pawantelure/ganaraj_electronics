
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    Numeric,
    DateTime,
    CheckConstraint
)

from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.sql import func

from sqlalchemy.orm import relationship

from db.base import Base


class Product(Base):

    __tablename__ = "products"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    sku = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    name = Column(
        String(255),
        nullable=False,
        index=True
    )

    brand = Column(
        String(100),
        nullable=False
    )

    category = Column(
        String(100),
        nullable=False,
        index=True
    )

    description = Column(
        Text,
        nullable=True
    )

    specifications = Column(
        JSONB,
        nullable=False,
        default=dict
    )

    mrp = Column(
        Numeric(10, 2),
        nullable=False
    )

    offer_percentage = Column(
        Numeric(5, 2),
        nullable=False,
        default=0
    )

    stock_quantity = Column(
        Integer,
        nullable=False,
        default=0
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    images = relationship(
        "ProductImage",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.display_order"
    )

    reviews = relationship(
        "ProductReview",
        back_populates="product",
        cascade="all, delete-orphan"
    )

    __table_args__ = (

        CheckConstraint(
            "mrp >= 0",
            name="check_product_mrp_positive"
        ),

        CheckConstraint(
            "offer_percentage >= 0 "
            "AND offer_percentage <= 100",
            name="check_product_offer_percentage"
        ),

        CheckConstraint(
            "stock_quantity >= 0",
            name="check_product_stock_quantity"
        ),
    )
