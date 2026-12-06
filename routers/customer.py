import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from core.security import decode_access_token
from db.session import get_db
from models.customer import Customer
from repositories.customer import get_customer_by_id
from schemas.customer import (
    CustomerChangePassword,
    CustomerDetailResponse,
    CustomerProfileUpdate,
    CustomerResponse
)
from services.customer import (
    change_customer_password,
    update_customer_profile
)

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

router = APIRouter(
    prefix="/customer",
    tags=["Customer"]
)


def get_current_customer(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Customer:

    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    role = payload.get("role")
    sub = payload.get("sub")

    if role != "CUSTOMER" or not sub:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Customer access only"
        )

    try:
        customer_id = int(sub)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject"
        )

    customer = get_customer_by_id(db, customer_id)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )

    if not customer.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customer account is inactive"
        )

    return customer


@router.get(
    "/profile",
    response_model=CustomerDetailResponse,
    summary="Get current customer profile"
)
def get_profile(
    current_customer: Customer = Depends(get_current_customer)
):
    return current_customer


@router.put(
    "/profile",
    response_model=CustomerResponse,
    summary="Update customer profile information"
)
def update_profile(
    payload: CustomerProfileUpdate,
    current_customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    return update_customer_profile(db, current_customer, payload)


@router.post(
    "/change-password",
    summary="Change customer account password"
)
def change_password(
    payload: CustomerChangePassword,
    current_customer: Customer = Depends(get_current_customer),
    db: Session = Depends(get_db)
):
    return change_customer_password(db, current_customer, payload)