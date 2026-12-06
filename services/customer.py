import logging
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import hash_password, verify_password
from models.customer import Customer
from repositories.customer import update_customer, update_customer_password
from schemas.customer import CustomerChangePassword, CustomerProfileUpdate

logger = logging.getLogger(__name__)


def update_customer_profile(
    db: Session,
    customer: Customer,
    data: CustomerProfileUpdate
) -> Customer:

    logger.info("Updating profile for customer: %s", customer.id)

    update_fields = {}
    if data.full_name is not None:
        update_fields["full_name"] = data.full_name
    if data.phone_number is not None:
        update_fields["phone_number"] = data.phone_number

    if not update_fields:
        return customer

    return update_customer(db, customer, update_fields)


def change_customer_password(
    db: Session,
    customer: Customer,
    data: CustomerChangePassword
) -> dict:

    logger.info("Changing password for customer: %s", customer.id)

    if not verify_password(data.current_password, customer.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    new_hash = hash_password(data.new_password)
    update_customer_password(db, customer, new_hash)

    return {"message": "Password changed successfully"}