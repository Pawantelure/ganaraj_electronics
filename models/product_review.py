
from sqlalchemy import (
    Column,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint
)

from sqlalchemy.sql import func

from sqlalchemy.orm import relationship

from db.base import Base


class ProductReview(Base):

    __tablename__ = "product_reviews"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    product_id = Column(
        Integer,
        ForeignKey(
            "products.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    customer_id = Column(
        Integer,
        ForeignKey(
            "customers.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    rating = Column(
        Integer,
        nullable=False
    )

    comment = Column(
        Text,
        nullable=True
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

    product = relationship(
        "Product",
        back_populates="reviews"
    )

    customer = relationship(
        "Customer"
    )

    __table_args__ = (

        CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="check_product_review_rating"
        ),

        UniqueConstraint(
            "product_id",
            "customer_id",
            name="unique_customer_product_review"
        ),
    )
