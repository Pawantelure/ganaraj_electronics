import secrets
import hashlib
import uuid
import logging

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from jose import jwt

from core.config import settings

from models.admin import Admin
from models.customer import Customer

from repositories.refresh_token import (
    create_refresh_token as save_refresh_token,
    get_refresh_token_by_hash,
    revoke_refresh_token,
    revoke_token_family,
    revoke_all_user_tokens
)

logger = logging.getLogger(__name__)


# Generate Access Token

def create_access_token(
    subject_id: int,
    subject_type: str
):

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(subject_id),
        "role": subject_type,
        "exp": expire
    }

    encoded_jwt = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    return encoded_jwt


# Generate raw Refresh Token

def generate_refresh_token():

    return secrets.token_urlsafe(64)


# Hash Refresh Token

def hash_refresh_token(
    refresh_token: str
):

    return hashlib.sha256(
        refresh_token.encode("utf-8")
    ).hexdigest()


# Create and save Refresh Token

def create_refresh_token(
    db: Session,
    subject_id: int,
    subject_type: str,
    family_id: str | None = None
):

    raw_token = generate_refresh_token()

    token_hash = hash_refresh_token(raw_token)

    expires_at = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )

    if family_id is None:

        family_id = str(uuid.uuid4())

    save_refresh_token(
        db=db,
        token_hash=token_hash,
        subject_id=subject_id,
        subject_type=subject_type,
        family_id=family_id,
        expires_at=expires_at
    )

    return raw_token


# Generate both tokens

def create_token_pair(
    db: Session,
    subject_id: int,
    subject_type: str
):

    access_token = create_access_token(
        subject_id=subject_id,
        subject_type=subject_type
    )

    refresh_token = create_refresh_token(
        db=db,
        subject_id=subject_id,
        subject_type=subject_type
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


# Get authenticated user
def get_token_subject(
    db: Session,
    subject_id: int,
    subject_type: str
):

    if subject_type == "CUSTOMER":

        user = db.query(Customer).filter(
            Customer.id == subject_id
        ).first()

    elif subject_type == "ADMIN":

        user = db.query(Admin).filter(
            Admin.id == subject_id
        ).first()

    else:

        return None

    if user is None or not user.is_active:

        return None

    return user


# Refresh token rotation

def refresh_access_token(
    db: Session,
    raw_refresh_token: str,
    expected_subject_type: str | None = None
):

    token_hash = hash_refresh_token(
        raw_refresh_token
    )

    db_token = get_refresh_token_by_hash(
        db,
        token_hash
    )

    if db_token is None:

        logger.warning("Invalid refresh token received")

        return None
    
    # Verify token belongs to the expected user type

    if (
        expected_subject_type is not None
        and db_token.subject_type != expected_subject_type
    ):

        logger.warning(
            "Refresh token subject type mismatch"
        )

        return None

    # Detect reuse of revoked token

    if db_token.revoked_at is not None:

        revoke_token_family(
            db,
            db_token.family_id
        )

        db.commit()

        logger.warning(
            "Previously revoked refresh token reused"
        )

        return None

    now = datetime.now(timezone.utc)

    expires_at = db_token.expires_at

    if expires_at.tzinfo is None:

        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    if expires_at <= now:

        revoke_refresh_token(
            db,
            db_token
        )

        db.commit()

        logger.warning("Expired refresh token received")

        return None

    # Check whether user still exists and is active

    user = get_token_subject(
        db=db,
        subject_id=db_token.subject_id,
        subject_type=db_token.subject_type
    )

    if user is None:

        revoke_token_family(
            db,
            db_token.family_id
        )

        db.commit()

        return None

    # Revoke old token

    revoke_refresh_token(
        db,
        db_token
    )

    # Generate new Access Token

    access_token = create_access_token(
        subject_id=db_token.subject_id,
        subject_type=db_token.subject_type
    )

    # Generate new Refresh Token in same family

    new_refresh_token = create_refresh_token(
        db=db,
        subject_id=db_token.subject_id,
        subject_type=db_token.subject_type,
        family_id=db_token.family_id
    )

    db.commit()

    logger.info(
        "Tokens successfully rotated for %s ID: %s",
        db_token.subject_type,
        db_token.subject_id
    )

    return {
        "access_token": access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer"
    }


# Logout

def logout_user(
    db: Session,
    raw_refresh_token: str,
    expected_subject_type: str | None = None
):

    token_hash = hash_refresh_token(
        raw_refresh_token
    )

    db_token = get_refresh_token_by_hash(
        db,
        token_hash
    )

    if db_token is None:
        return False

    if (
        expected_subject_type is not None
        and db_token.subject_type != expected_subject_type
    ):
        return False

    if db_token.revoked_at is not None:
        return True

    # Revoke all tokens belonging to this login session
    revoke_token_family(
        db,
        db_token.family_id
    )

    db.commit()

    logger.info(
        "User session logged out. Subject type: %s, ID: %s",
        db_token.subject_type,
        db_token.subject_id
    )

    return True