import logging
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from models.enquiry import Enquiry
from repositories import enquiry as enquiry_repo
from repositories import product_repository
from schemas.enquiry import EnquiryCreate, EnquiryReplyRequest

logger = logging.getLogger(__name__)


def create_customer_enquiry(
    db: Session,
    customer_id: int,
    data: EnquiryCreate
) -> Enquiry:

    product = product_repository.get_product_by_id(db, data.product_id)
    if not product or not product.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found or is no longer available"
        )

    new_enquiry = Enquiry(
        product_id=data.product_id,
        customer_id=customer_id,
        subject=data.subject,
        message=data.message,
        status="OPEN"
    )

    return enquiry_repo.create_enquiry(db, new_enquiry)


def get_customer_enquiries(
    db: Session,
    customer_id: int,
    page: int = 1,
    page_size: int = 20
) -> dict:

    total, items = enquiry_repo.get_enquiries_by_customer(
        db=db,
        customer_id=customer_id,
        page=page,
        page_size=page_size
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "enquiries": items
    }


def get_admin_enquiries(
    db: Session,
    status_filter: str | None = None,
    product_id: int | None = None,
    page: int = 1,
    page_size: int = 20
) -> dict:

    total, items = enquiry_repo.get_all_enquiries(
        db=db,
        status_filter=status_filter,
        product_id=product_id,
        page=page,
        page_size=page_size
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "enquiries": items
    }


def reply_to_enquiry(
    db: Session,
    enquiry_id: int,
    admin_id: int,
    data: EnquiryReplyRequest
) -> Enquiry:

    enquiry = enquiry_repo.get_enquiry_by_id(db, enquiry_id)
    if not enquiry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Enquiry not found"
        )

    return enquiry_repo.save_admin_reply(
        db=db,
        enquiry=enquiry,
        admin_id=admin_id,
        reply_text=data.admin_reply
    )