from datetime import datetime, timezone
import logging
from sqlalchemy.orm import Session

from models.enquiry import Enquiry

logger = logging.getLogger(__name__)


def create_enquiry(db: Session, enquiry: Enquiry) -> Enquiry:

    try:
        db.add(enquiry)
        db.commit()
        db.refresh(enquiry)
        logger.info("Enquiry created with ID: %s", enquiry.id)
        return enquiry
    except Exception:
        db.rollback()
        logger.exception("Failed to create enquiry")
        raise


def get_enquiry_by_id(db: Session, enquiry_id: int) -> Enquiry | None:

    return db.query(Enquiry).filter(Enquiry.id == enquiry_id).first()


def get_enquiries_by_customer(
    db: Session,
    customer_id: int,
    page: int = 1,
    page_size: int = 20
) -> tuple[int, list[Enquiry]]:

    query = db.query(Enquiry).filter(Enquiry.customer_id == customer_id)
    total = query.count()
    items = (
        query.order_by(Enquiry.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return total, items


def get_all_enquiries(
    db: Session,
    status_filter: str | None = None,
    product_id: int | None = None,
    page: int = 1,
    page_size: int = 20
) -> tuple[int, list[Enquiry]]:

    query = db.query(Enquiry)

    if status_filter:
        query = query.filter(Enquiry.status == status_filter.upper())
    if product_id:
        query = query.filter(Enquiry.product_id == product_id)

    total = query.count()
    items = (
        query.order_by(Enquiry.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return total, items


def save_admin_reply(
    db: Session,
    enquiry: Enquiry,
    admin_id: int,
    reply_text: str
) -> Enquiry:

    try:
        enquiry.admin_reply = reply_text
        enquiry.replied_by_admin_id = admin_id
        enquiry.replied_at = datetime.now(timezone.utc)
        enquiry.status = "REPLIED"
        db.commit()
        db.refresh(enquiry)
        logger.info("Admin %s replied to enquiry %s", admin_id, enquiry.id)
        return enquiry
    except Exception:
        db.rollback()
        logger.exception("Failed to save admin reply for enquiry %s", enquiry.id)
        raise