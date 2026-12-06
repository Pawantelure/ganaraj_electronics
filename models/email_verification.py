
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    UniqueConstraint
)

from sqlalchemy.sql import func

from db.base import Base


class EmailVerification(Base):

    __tablename__ = "email_verifications"

    __table_args__ = (
        UniqueConstraint(
            "email",
            "otp_purpose",
            name="uq_email_verification_email_purpose"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    email = Column(
        String(150),
        nullable=False,
        index=True
    )

    otp_purpose = Column(
        String(50),
        nullable=False
    )

    otp_hash = Column(
        String(255),
        nullable=False
    )

    otp_expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    attempts = Column(
        Integer,
        default=0,
        nullable=False
    )

    last_sent_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    is_verified = Column(
        Boolean,
        default=False,
        nullable=False
    )

    verification_token_hash = Column(
        String(255),
        nullable=True
    )

    verification_expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
