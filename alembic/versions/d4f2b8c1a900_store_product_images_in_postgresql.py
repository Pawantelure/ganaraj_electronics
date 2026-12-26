"""store product images in postgresql

Revision ID: d4f2b8c1a900
Revises: 66f6faef1674
Create Date: 2026-12-26

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d4f2b8c1a900"
down_revision: Union[str, Sequence[str], None] = "66f6faef1674"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "product_images",
        sa.Column("image_data", sa.LargeBinary(), nullable=True),
    )
    op.add_column(
        "product_images",
        sa.Column("content_type", sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("product_images", "content_type")
    op.drop_column("product_images", "image_data")
