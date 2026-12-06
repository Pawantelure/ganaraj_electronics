import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Index
)

from db.base import Base


class RefreshToken(Base):

    __tablename__ = "refresh_tokens"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    token_hash = Column(
        String(64),
        nullable=False,
        unique=True,
        index=True
    )

    subject_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    subject_type = Column(
        String(20),
        nullable=False
    )

    family_id = Column(
        String(36),
        nullable=False,
        index=True,
        default=lambda: str(uuid.uuid4())
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    revoked_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    __table_args__ = (
        Index(
            "ix_refresh_token_subject",
            "subject_id",
            "subject_type"
        ),
    )