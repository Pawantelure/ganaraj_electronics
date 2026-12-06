import logging
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from core.permissions import AdminOnly, CustomerOnly
from db.session import get_db
from schemas.enquiry import (
    EnquiryCreate,
    EnquiryListResponse,
    EnquiryReplyRequest,
    EnquiryResponse
)
from services import enquiry as enquiry_service

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/enquiries",
    tags=["Enquiries"]
)


# =========================================
# CUSTOMER: CREATE PRODUCT ENQUIRY (LOGIN REQUIRED)
# =========================================

@router.post(
    "/",
    response_model=EnquiryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Customer submits an enquiry about a product"
)
def create_enquiry(
    payload: EnquiryCreate,
    current_customer: CustomerOnly,
    db: Session = Depends(get_db)
):
    return enquiry_service.create_customer_enquiry(
        db=db,
        customer_id=current_customer["user_id"],
        data=payload
    )


# =========================================
# CUSTOMER: VIEW MY ENQUIRIES & REPLIES (LOGIN REQUIRED)
# =========================================

@router.get(
    "/my",
    response_model=EnquiryListResponse,
    summary="Customer views their own enquiries and shop owner replies"
)
def get_my_enquiries(
    current_customer: CustomerOnly,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return enquiry_service.get_customer_enquiries(
        db=db,
        customer_id=current_customer["user_id"],
        page=page,
        page_size=page_size
    )


# =========================================
# ADMIN / OWNER: VIEW ALL ENQUIRIES
# =========================================

@router.get(
    "/admin/all",
    response_model=EnquiryListResponse,
    summary="Shop owner views all customer enquiries"
)
def get_all_enquiries_admin(
    current_admin: AdminOnly,
    status_filter: str | None = Query(default=None, description="Filter by OPEN, REPLIED, or CLOSED"),
    product_id: int | None = Query(default=None, gt=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return enquiry_service.get_admin_enquiries(
        db=db,
        status_filter=status_filter,
        product_id=product_id,
        page=page,
        page_size=page_size
    )


# =========================================
# ADMIN / OWNER: REPLY TO ENQUIRY
# =========================================

@router.post(
    "/admin/{enquiry_id}/reply",
    response_model=EnquiryResponse,
    summary="Shop owner replies to a customer enquiry"
)
def reply_to_enquiry_admin(
    enquiry_id: int,
    payload: EnquiryReplyRequest,
    current_admin: AdminOnly,
    db: Session = Depends(get_db)
):
    return enquiry_service.reply_to_enquiry(
        db=db,
        enquiry_id=enquiry_id,
        admin_id=current_admin["user_id"],
        data=payload
    )