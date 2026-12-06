import logging

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from models.refresh_token import RefreshToken


logger = logging.getLogger(__name__)


def create_refresh_token(
    db: Session,
    token_hash: str,
    subject_id: int,
    subject_type: str,
    family_id: str,
    expires_at: datetime
):

    try:

        db_token = RefreshToken(
            token_hash=token_hash,
            subject_id=subject_id,
            subject_type=subject_type,
            family_id=family_id,
            expires_at=expires_at
        )

        db.add(db_token)

        db.flush()

        logger.info(
            "Refresh token created for %s ID: %s",
            subject_type,
            subject_id
        )

        return db_token

    except Exception:

        logger.exception("Failed to create refresh token")

        raise


def get_refresh_token_by_hash(
    db: Session,
    token_hash: str
):

    return (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == token_hash
        )
        .with_for_update()
        .first()
    )


def revoke_refresh_token(
    db: Session,
    refresh_token: RefreshToken
):

    refresh_token.revoked_at = datetime.now(timezone.utc)

    db.flush()

    logger.info(
        "Refresh token revoked. Token ID: %s",
        refresh_token.id
    )


def revoke_token_family(
    db: Session,
    family_id: str
):

    now = datetime.now(timezone.utc)

    db.query(RefreshToken).filter(
        RefreshToken.family_id == family_id,
        RefreshToken.revoked_at.is_(None)
    ).update(
        {
            RefreshToken.revoked_at: now
        },
        synchronize_session=False
    )

    db.flush()

    logger.warning(
        "Refresh token family revoked: %s",
        family_id
    )


def revoke_all_user_tokens(
    db: Session,
    subject_id: int,
    subject_type: str
):

    now = datetime.now(timezone.utc)

    db.query(RefreshToken).filter(
        RefreshToken.subject_id == subject_id,
        RefreshToken.subject_type == subject_type,
        RefreshToken.revoked_at.is_(None)
    ).update(
        {
            RefreshToken.revoked_at: now
        },
        synchronize_session=False
    )

    db.flush()

    logger.info(
        "All refresh tokens revoked for %s ID: %s",
        subject_type,
        subject_id
    )