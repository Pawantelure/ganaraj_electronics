
import logging

from sqlalchemy import or_
from sqlalchemy.orm import Session

from models.admin import Admin


logger = logging.getLogger(__name__)


def get_admin_by_email(
    db: Session,
    email: str
) -> Admin | None:

    logger.info("Fetching admin by email")

    return db.query(Admin).filter(
        Admin.email == email
    ).first()


def get_admin_by_username(
    db: Session,
    username: str
) -> Admin | None:

    logger.info("Fetching admin by username")

    return db.query(Admin).filter(
        Admin.username == username
    ).first()


def get_admin_by_email_or_username(
    db: Session,
    identifier: str
) -> Admin | None:

    logger.info("Fetching admin by username or email")

    return db.query(Admin).filter(
        or_(
            Admin.email == identifier,
            Admin.username == identifier
        )
    ).first()


def create_admin(
    db: Session,
    admin: Admin
) -> Admin:

    try:

        db.add(admin)

        db.commit()

        db.refresh(admin)

        logger.info(
            "Admin created successfully. ID: %s",
            admin.id
        )

        return admin

    except Exception:

        db.rollback()

        logger.exception("Failed to create admin")

        raise


def update_admin_password(
    db: Session,
    admin: Admin,
    new_password_hash: str
) -> Admin:

    try:

        admin.hashed_password = new_password_hash

        db.commit()

        db.refresh(admin)

        logger.info(
            "Admin password updated. ID: %s",
            admin.id
        )

        return admin

    except Exception:

        db.rollback()

        logger.exception("Failed to update admin password")

        raise
