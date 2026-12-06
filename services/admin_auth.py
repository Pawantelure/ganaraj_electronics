
import logging
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from sqlalchemy.orm import Session

from models.admin import Admin

from core.security import (
    hash_password,
    hash_token,
    verify_password,
    verify_token_hash
)

from repositories.admin_auth import (
    get_admin_by_email,
    get_admin_by_username,
    get_admin_by_email_or_username,
    create_admin,
    update_admin_password
)

from repositories.email_verification import (
    get_verification_by_email,
    create_or_update_otp,
    increment_attempts,
    mark_email_as_verified,
    delete_verification
)

from schemas.admin import (
    AdminRegister,
    AdminLogin,
    AdminResponse,
    AdminTokenResponse,
    AdminResetPasswordRequest
)

from schemas.email_verification import (
    SendRegistrationOTPRequest,
    VerifyOTPRequest,
    VerifyOTPResponse
)

from services.email_service import send_otp_email

from services.token_service import create_token_pair


logger = logging.getLogger(__name__)


OTP_EXPIRY_MINUTES = 5
OTP_COOLDOWN_SECONDS = 60
MAX_OTP_ATTEMPTS = 5
VERIFICATION_VALIDITY_MINUTES = 15


ADMIN_REGISTRATION = "ADMIN_REGISTRATION"
ADMIN_PASSWORD_RESET = "ADMIN_PASSWORD_RESET"


# STEP 1: Send Admin Registration OTP

async def send_admin_registration_otp(
    db: Session,
    data: SendRegistrationOTPRequest
) -> dict:

    logger.info(
        "Admin registration OTP requested: %s",
        data.email
    )

    if get_admin_by_email(db, data.email):

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    if get_admin_by_username(db, data.username):

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken"
        )

    now = datetime.now(timezone.utc)

    existing_record = get_verification_by_email(
        db,
        data.email,
        ADMIN_REGISTRATION
    )

    if existing_record and existing_record.last_sent_at:

        last_sent = existing_record.last_sent_at

        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(
                tzinfo=timezone.utc
            )

        elapsed = (now - last_sent).total_seconds()

        if elapsed < OTP_COOLDOWN_SECONDS:

            remaining = int(
                OTP_COOLDOWN_SECONDS - elapsed
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {remaining} seconds before requesting OTP"
            )

    otp = f"{secrets.randbelow(900000) + 100000}"

    otp_hash = hash_token(otp)

    otp_expires_at = now + timedelta(
        minutes=OTP_EXPIRY_MINUTES
    )

    create_or_update_otp(
        db=db,
        email=data.email,
        purpose=ADMIN_REGISTRATION,
        otp_hash=otp_hash,
        otp_expires_at=otp_expires_at,
        last_sent_at=now
    )

    email_sent = await send_otp_email(
        recipient_email=data.email,
        otp=otp
    )

    if not email_sent:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send verification email"
        )

    return {
        "message": "Admin registration OTP sent successfully"
    }


# STEP 2: Verify Admin Registration OTP

def verify_admin_registration_otp(
    db: Session,
    data: VerifyOTPRequest
) -> VerifyOTPResponse:

    record = get_verification_by_email(
        db,
        data.email,
        ADMIN_REGISTRATION
    )

    if not record:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No registration OTP found. Please request OTP."
        )

    now = datetime.now(timezone.utc)

    expires_at = record.otp_expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    if expires_at < now:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired"
        )

    if record.attempts >= MAX_OTP_ATTEMPTS:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum OTP attempts exceeded"
        )

    if not verify_token_hash(
        data.otp,
        record.otp_hash
    ):

        increment_attempts(db, record)

        remaining = MAX_OTP_ATTEMPTS - record.attempts

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. {remaining} attempts remaining."
        )

    verification_expires_at = now + timedelta(
        minutes=VERIFICATION_VALIDITY_MINUTES
    )

    mark_email_as_verified(
        db,
        record,
        verification_expires_at
    )

    return VerifyOTPResponse(
        message="Admin email verified successfully",
        is_verified=True
    )


# STEP 3: Register Admin

def register_admin(
    db: Session,
    data: AdminRegister
) -> Admin:

    logger.info(
        "Completing Admin registration: %s",
        data.email
    )

    record = get_verification_by_email(
        db,
        data.email,
        ADMIN_REGISTRATION
    )

    if not record or not record.is_verified:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please verify your email first"
        )

    now = datetime.now(timezone.utc)

    verification_expires_at = record.verification_expires_at

    if verification_expires_at and verification_expires_at.tzinfo is None:

        verification_expires_at = verification_expires_at.replace(
            tzinfo=timezone.utc
        )

    if (
        not verification_expires_at
        or verification_expires_at < now
    ):

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email verification expired. Please verify again."
        )

    if get_admin_by_email(db, data.email):

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email is already registered"
        )

    if get_admin_by_username(db, data.username):

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken"
        )

    new_admin = Admin(
        full_name=data.full_name,
        username=data.username,
        email=data.email,
        phone_number=data.phone_number,
        hashed_password=hash_password(data.password),
        is_email_verified=True,
        is_active=True
    )

    try:

        created_admin = create_admin(
            db,
            new_admin
        )

        delete_verification(
            db,
            data.email,
            ADMIN_REGISTRATION
        )

        logger.info(
            "Admin registration completed. ID: %s",
            created_admin.id
        )

        return created_admin

    except Exception:

        db.rollback()

        logger.exception("Admin registration failed")

        raise


# STEP 4: Admin Login

def authenticate_admin(
    db: Session,
    login_data: AdminLogin
) -> AdminTokenResponse:

    logger.info(
        "Admin login attempt: %s",
        login_data.identifier
    )

    admin = get_admin_by_email_or_username(
        db,
        login_data.identifier
    )

    if not admin:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )

    if not admin.is_active:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin account is deactivated"
        )

    if not admin.is_email_verified:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email first"
        )

    if not verify_password(
        login_data.password,
        admin.hashed_password
    ):

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )

    try:

        tokens = create_token_pair(
            db=db,
            subject_id=admin.id,
            subject_type="ADMIN"
        )

        db.commit()

        logger.info(
            "Admin login successful. ID: %s",
            admin.id
        )

        return AdminTokenResponse(
            message="Admin login successful",
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type=tokens["token_type"],
            admin=AdminResponse.model_validate(admin)
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Admin login failed while generating tokens"
        )

        raise


# STEP 5: Send Admin Password Reset OTP

async def send_admin_password_reset_otp(
    db: Session,
    email: str
) -> dict:

    logger.info(
        "Admin password reset requested: %s",
        email
    )

    admin = get_admin_by_email(
        db,
        email
    )

    generic_message = (
        "If this email is registered, a password reset OTP has been sent."
    )

    if not admin:

        return {"message": generic_message}

    if not admin.is_active:

        return {"message": generic_message}

    now = datetime.now(timezone.utc)

    existing_record = get_verification_by_email(
        db,
        email,
        ADMIN_PASSWORD_RESET
    )

    if existing_record and existing_record.last_sent_at:

        last_sent = existing_record.last_sent_at

        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(
                tzinfo=timezone.utc
            )

        elapsed = (now - last_sent).total_seconds()

        if elapsed < OTP_COOLDOWN_SECONDS:

            remaining = int(
                OTP_COOLDOWN_SECONDS - elapsed
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {remaining} seconds before requesting OTP"
            )

    otp = f"{secrets.randbelow(900000) + 100000}"

    otp_hash = hash_token(otp)

    otp_expires_at = now + timedelta(
        minutes=OTP_EXPIRY_MINUTES
    )

    create_or_update_otp(
        db=db,
        email=email,
        purpose=ADMIN_PASSWORD_RESET,
        otp_hash=otp_hash,
        otp_expires_at=otp_expires_at,
        last_sent_at=now
    )

    email_sent = await send_otp_email(
        recipient_email=email,
        otp=otp
    )

    if not email_sent:

        logger.error(
            "Admin password reset email failed: %s",
            email
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to send password reset email"
        )

    return {"message": generic_message}


# STEP 6: Reset Admin Password

def reset_admin_password(
    db: Session,
    data: AdminResetPasswordRequest
) -> dict:

    logger.info(
        "Admin password reset attempt: %s",
        data.email
    )

    record = get_verification_by_email(
        db,
        data.email,
        ADMIN_PASSWORD_RESET
    )

    if not record:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No password reset OTP found"
        )

    now = datetime.now(timezone.utc)

    expires_at = record.otp_expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(
            tzinfo=timezone.utc
        )

    if expires_at < now:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OTP has expired. Please request a new OTP."
        )

    if record.attempts >= MAX_OTP_ATTEMPTS:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum OTP attempts exceeded"
        )

    if not verify_token_hash(
        data.otp,
        record.otp_hash
    ):

        increment_attempts(db, record)

        remaining = MAX_OTP_ATTEMPTS - record.attempts

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid OTP. {remaining} attempts remaining."
        )

    admin = get_admin_by_email(
        db,
        data.email
    )

    if not admin:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Admin account not found"
        )

    try:

        update_admin_password(
            db,
            admin,
            hash_password(data.new_password)
        )

        delete_verification(
            db,
            data.email,
            ADMIN_PASSWORD_RESET
        )

        # Revoke all existing Admin refresh tokens
        from repositories.refresh_token import revoke_all_user_tokens

        revoke_all_user_tokens(
            db=db,
            subject_id=admin.id,
            subject_type="ADMIN"
        )

        db.commit()

        logger.info(
            "Admin password reset successful. ID: %s",
            admin.id
        )

        return {
            "message": (
                "Password reset successfully. "
                "Please login with your new password."
            )
        }

    except Exception:

        db.rollback()

        logger.exception("Admin password reset failed")

        raise
