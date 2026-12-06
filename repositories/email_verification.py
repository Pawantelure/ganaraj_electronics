
from datetime import datetime
import logging

from sqlalchemy.orm import Session

from models.email_verification import EmailVerification


logger = logging.getLogger(__name__)


def get_verification_by_email(
    db: Session,
    email: str,
    purpose: str
) -> EmailVerification | None:

    logger.info(
        "Fetching verification record for email: %s, purpose: %s",
        email,
        purpose
    )

    return db.query(EmailVerification).filter(
        EmailVerification.email == email,
        EmailVerification.otp_purpose == purpose
    ).first()


def create_or_update_otp(
    db: Session,
    email: str,
    purpose: str,
    otp_hash: str,
    otp_expires_at: datetime,
    last_sent_at: datetime
) -> EmailVerification:

    try:

        record = get_verification_by_email(
            db,
            email,
            purpose
        )

        if record:

            record.otp_hash = otp_hash
            record.otp_expires_at = otp_expires_at
            record.attempts = 0
            record.last_sent_at = last_sent_at
            record.is_verified = False
            record.verification_token_hash = None
            record.verification_expires_at = None

        else:

            record = EmailVerification(
                email=email,
                otp_purpose=purpose,
                otp_hash=otp_hash,
                otp_expires_at=otp_expires_at,
                attempts=0,
                last_sent_at=last_sent_at,
                is_verified=False
            )

            db.add(record)

        db.commit()
        db.refresh(record)

        logger.info(
            "OTP saved successfully for %s (%s)",
            email,
            purpose
        )

        return record

    except Exception:

        db.rollback()

        logger.exception("Failed to save OTP")

        raise


def increment_attempts(
    db: Session,
    verification: EmailVerification
) -> EmailVerification:

    try:

        verification.attempts += 1

        db.commit()
        db.refresh(verification)

        logger.info(
            "OTP attempts incremented for %s: %s",
            verification.email,
            verification.attempts
        )

        return verification

    except Exception:

        db.rollback()

        logger.exception("Failed to increment OTP attempts")

        raise


def mark_email_as_verified(
    db: Session,
    verification: EmailVerification,
    expires_at: datetime
) -> EmailVerification:

    try:

        verification.is_verified = True

        verification.verification_expires_at = expires_at

        db.commit()
        db.refresh(verification)

        logger.info(
            "Email verified successfully: %s",
            verification.email
        )

        return verification

    except Exception:

        db.rollback()

        logger.exception("Failed to verify email")

        raise


def delete_verification(
    db: Session,
    email: str,
    purpose: str
) -> None:

    try:

        record = get_verification_by_email(
            db,
            email,
            purpose
        )

        if record:

            db.delete(record)

            db.commit()

            logger.info(
                "Verification record deleted: %s (%s)",
                email,
                purpose
            )

    except Exception:

        db.rollback()

        logger.exception("Failed to delete verification record")

        raise
