from datetime import datetime, timedelta, timezone
import logging
import secrets

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.security import (
    hash_password,
    hash_token,
    verify_password,
    verify_token_hash
)

from services.token_service import create_token_pair

from models.customer import Customer
from repositories.customer import (
    create_customer,
    get_customer_by_email,
    get_customer_by_email_or_username,
    get_customer_by_username,
    update_customer_password
)
from repositories.email_verification import (
    create_or_update_otp,
    delete_verification,
    get_verification_by_email,
    increment_attempts,
    mark_email_as_verified
)
from schemas.customer import (
    CustomerLogin,
    CustomerRegister,
    CustomerResponse,
    CustomerTokenResponse,
    ResetPasswordRequest
)
from schemas.email_verification import (
    SendRegistrationOTPRequest,
    VerifyOTPRequest,
    VerifyOTPResponse
)
from services.email_service import send_otp_email

logger = logging.getLogger(__name__)

OTP_EXPIRY_MINUTES = 5
OTP_COOLDOWN_SECONDS = 60
MAX_OTP_ATTEMPTS = 5
VERIFICATION_VALIDITY_MINUTES = 15

CUSTOMER_REGISTRATION = "CUSTOMER_REGISTRATION"
CUSTOMER_PASSWORD_RESET = "CUSTOMER_PASSWORD_RESET"

async def send_registration_otp(
    db: Session,
    data: SendRegistrationOTPRequest
) -> dict:

    logger.info("Request to send registration OTP for: %s", data.email)

    # 1. Check if email is already registered
    if get_customer_by_email(db, data.email):
        logger.warning("Registration OTP requested for existing email: %s", data.email)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists"
        )

    # 2. Check if username is already taken upfront
    if get_customer_by_username(db, data.username):
        logger.warning("Registration OTP requested for existing username: %s", data.username)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken. Please choose another username."
        )

    # 3. Check cooldown between OTP requests (60 seconds)
    now = datetime.now(timezone.utc)
        # Line 81 - Pass CUSTOMER_REGISTRATION as purpose
    existing_record = get_verification_by_email(
        db,
        data.email,
        CUSTOMER_REGISTRATION
    )
    
    if existing_record and existing_record.last_sent_at:
        last_sent = existing_record.last_sent_at
        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(tzinfo=timezone.utc)

        elapsed = (now - last_sent).total_seconds()
        if elapsed < OTP_COOLDOWN_SECONDS:
            remaining = int(OTP_COOLDOWN_SECONDS - elapsed)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {remaining} seconds before requesting a new OTP"
            )

    # 4. Generate 6-digit OTP & save hash
    otp = f"{secrets.randbelow(900000) + 100000}"
    otp_hash = hash_token(otp)
    otp_expires_at = now + timedelta(minutes=OTP_EXPIRY_MINUTES)

    create_or_update_otp(
        db=db,
        email=data.email,
        purpose=CUSTOMER_REGISTRATION,
        otp_hash=otp_hash,
        otp_expires_at=otp_expires_at,
        last_sent_at=now
    )

    # 5. Send OTP via Brevo
    email_sent = await send_otp_email(recipient_email=data.email, otp=otp)
    if not email_sent:
        logger.error("Failed to send OTP email to: %s", data.email)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send verification email. Please try again later."
        )

    return {"message": "Verification OTP sent successfully to your email"}


def verify_registration_otp(
    db: Session,
    data: VerifyOTPRequest
) -> VerifyOTPResponse:

    logger.info("Verifying registration OTP for: %s", data.email)

    # record = get_verification_by_email(db, data.email)
    
    record = get_verification_by_email(
        db,
        data.email,
        CUSTOMER_REGISTRATION
    )
    
    
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No OTP request found for this email. Please click 'Send OTP' first."
        )

    now = datetime.now(timezone.utc)
    expires_at = record.otp_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    # 1. Check expiration
    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired. Please request a new one."
        )

    # 2. Check maximum attempts
    if record.attempts >= MAX_OTP_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum OTP attempts exceeded. Please request a new OTP."
        )

    # 3. Check OTP match
    if not verify_token_hash(data.otp, record.otp_hash):
        increment_attempts(db, record)
        remaining = MAX_OTP_ATTEMPTS - (record.attempts)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. {remaining} attempt(s) remaining."
        )

    # 4. Mark verified in DB (Valid for 15 minutes to complete the form)
    verification_expires_at = now + timedelta(minutes=VERIFICATION_VALIDITY_MINUTES)
    mark_email_as_verified(db, record, expires_at=verification_expires_at)

    logger.info("OTP verified successfully in DB for: %s", data.email)

    return VerifyOTPResponse(
        message="Email verified successfully. You can now complete the registration form.",
        is_verified=True
    )


def register_customer(
    db: Session,
    data: CustomerRegister
) -> Customer:

    logger.info("Finalizing registration for: %s", data.email)

    # 1. Check if email was verified in DB
    record = get_verification_by_email(
        db,
        data.email,
        CUSTOMER_REGISTRATION
    )
    if not record or not record.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email has not been verified. Please verify your OTP first."
        )

    # 2. Check if the verification validity window has expired (15 mins)
    now = datetime.now(timezone.utc)
    token_expiry = record.verification_expires_at
    if token_expiry and token_expiry.tzinfo is None:
        token_expiry = token_expiry.replace(tzinfo=timezone.utc)

    if not token_expiry or token_expiry < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email verification has expired. Please verify your email again."
        )

    # 3. Final duplicate check
    if get_customer_by_email(db, data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    if get_customer_by_username(db, data.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken"
        )

    # 4. Create customer record
    new_customer = Customer(
        full_name=data.full_name,
        username=data.username,
        email=data.email,
        phone_number=data.phone_number,
        hashed_password=hash_password(data.password),
        is_email_verified=True,
        is_active=True
    )

    created = create_customer(db, new_customer)

    # 5. Clean up verification record
    delete_verification(
        db,
        data.email,
        CUSTOMER_REGISTRATION
    )

    logger.info("Customer registered successfully with ID: %s", created.id)
    return created


def authenticate_customer(
    db: Session,
    login_data: CustomerLogin
) -> CustomerTokenResponse:

    logger.info(
        "Customer login attempt for: %s",
        login_data.identifier
    )

    customer = get_customer_by_email_or_username(
        db,
        login_data.identifier
    )

    if not customer:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not customer.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is deactivated. Please contact support."
        )

    if not verify_password(
        login_data.password,
        customer.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:

        # Generate Access Token and Refresh Token
        tokens = create_token_pair(
            db=db,
            subject_id=customer.id,
            subject_type="CUSTOMER"
        )

        # Persist the newly created refresh-token record
        db.commit()

        logger.info(
            "Customer login successful. Customer ID: %s",
            customer.id
        )

        return CustomerTokenResponse(
            message="Login successful",
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type=tokens["token_type"],
            customer=CustomerResponse.model_validate(customer)
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Customer login failed while generating tokens"
        )

        raise


async def send_password_reset_otp(db: Session, email: str) -> dict:

    logger.info("Password reset OTP requested for: %s", email)

    customer = get_customer_by_email(db, email)
    if not customer:
        return {"message": "If this email is registered, a password reset OTP has been sent."}

    now = datetime.now(timezone.utc)
    existing_record = get_verification_by_email(
        db,
        email,
        CUSTOMER_PASSWORD_RESET
    )
    
    if existing_record and existing_record.last_sent_at:
        last_sent = existing_record.last_sent_at
        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(tzinfo=timezone.utc)

        elapsed = (now - last_sent).total_seconds()
        if elapsed < OTP_COOLDOWN_SECONDS:
            remaining = int(OTP_COOLDOWN_SECONDS - elapsed)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {remaining} seconds before requesting a new OTP"
            )

    otp = f"{secrets.randbelow(900000) + 100000}"
    otp_hash = hash_token(otp)
    otp_expires_at = now + timedelta(minutes=OTP_EXPIRY_MINUTES)

    create_or_update_otp(
        db=db,
        email=email,
        purpose=CUSTOMER_PASSWORD_RESET,
        otp_hash=otp_hash,
        otp_expires_at=otp_expires_at,
        last_sent_at=now
    )


    await send_otp_email(recipient_email=email, otp=otp)
    return {"message": "If this email is registered, a password reset OTP has been sent."}


def reset_customer_password(
    db: Session,
    data: ResetPasswordRequest
) -> dict:

    logger.info("Resetting customer password for: %s", data.email)

    record = get_verification_by_email(
        db,
        data.email,
        CUSTOMER_PASSWORD_RESET
    )
    
    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No password reset request found for this email"
        )

    now = datetime.now(timezone.utc)
    expires_at = record.otp_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired. Please request a new one."
        )

    if not verify_token_hash(data.otp, record.otp_hash):
        increment_attempts(db, record)
        remaining = MAX_OTP_ATTEMPTS - (record.attempts)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. {remaining} attempt(s) remaining."
        )

    customer = get_customer_by_email(db, data.email)
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer account not found"
        )

    new_hash = hash_password(data.new_password)
    update_customer_password(db, customer, new_hash)
    delete_verification(
        db,
        data.email,
        CUSTOMER_PASSWORD_RESET
    )

    return {"message": "Password has been reset successfully. Please log in with your new password."}