
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    LargeBinary
)

from sqlalchemy.sql import func

from sqlalchemy.orm import deferred, relationship

from db.base import Base


class ProductImage(Base):

    __tablename__ = "product_images"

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

    image_url = Column(
        String(500),
        nullable=False
    )

    image_data = deferred(
        Column(
            LargeBinary,
            nullable=True
        )
    )

    content_type = Column(
        String(100),
        nullable=True
    )

    display_order = Column(
        Integer,
        nullable=False,
        default=0
    )

    is_primary = Column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    product = relationship(
        "Product",
        back_populates="images"
    )
