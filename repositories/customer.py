import logging
from sqlalchemy import or_
from sqlalchemy.orm import Session

from models.customer import Customer

logger = logging.getLogger(__name__)


def get_customer_by_id(db: Session, customer_id: int) -> Customer | None:

    logger.info("Fetching customer by id: %s", customer_id)
    return db.query(Customer).filter(Customer.id == customer_id).first()


def get_customer_by_email(db: Session, email: str) -> Customer | None:

    logger.info("Fetching customer by email: %s", email)
    return db.query(Customer).filter(Customer.email == email).first()


def get_customer_by_username(db: Session, username: str) -> Customer | None:

    logger.info("Fetching customer by username: %s", username)
    return db.query(Customer).filter(Customer.username == username).first()


def get_customer_by_email_or_username(
    db: Session,
    identifier: str
) -> Customer | None:

    logger.info("Fetching customer by email or username")
    return db.query(Customer).filter(
        or_(
            Customer.email == identifier,
            Customer.username == identifier
        )
    ).first()


def create_customer(db: Session, customer: Customer) -> Customer:   # Python मध्ये -> Customer याचा उपयोग function मधून कोणत्या प्रकारचा data परत (return) मिळणार आहे हे सांगण्यासाठी केला जातो.

    try:
        db.add(customer)
        db.commit()
        db.refresh(customer)
        logger.info("Customer record created successfully: %s", customer.id)
        return customer
    except Exception:
        db.rollback()
        logger.exception("Failed to create customer record")
        raise


def update_customer(
    db: Session,
    customer: Customer,
    update_data: dict
) -> Customer:

    try:
        for field, value in update_data.items():
            setattr(customer, field, value)

        db.commit()
        db.refresh(customer)
        logger.info("Customer record updated successfully: %s", customer.id)
        return customer
    except Exception:
        db.rollback()
        logger.exception("Failed to update customer record")
        raise


def update_customer_password(
    db: Session,
    customer: Customer,
    hashed_password: str
) -> Customer:

    try:
        customer.hashed_password = hashed_password
        db.commit()
        db.refresh(customer)
        logger.info("Customer password updated successfully: %s", customer.id)
        return customer
    except Exception:
        db.rollback()
        logger.exception("Failed to update customer password")
        raise