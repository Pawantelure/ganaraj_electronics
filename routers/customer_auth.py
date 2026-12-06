
import logging

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from db.session import get_db

from schemas.customer import (
    CustomerLogin,
    CustomerRegister,
    CustomerResponse,
    CustomerTokenResponse,
    ForgotPasswordRequest,
    ResetPasswordRequest
)

from schemas.email_verification import (
    SendRegistrationOTPRequest,
    VerifyOTPRequest,
    VerifyOTPResponse
)

from schemas.token import (
    TokenResponse,
    RefreshTokenRequest,
    LogoutRequest
)

from services.customer_auth import (
    authenticate_customer,
    register_customer,
    reset_customer_password,
    send_password_reset_otp,
    send_registration_otp,
    verify_registration_otp
)

from services.token_service import (
    refresh_access_token,
    logout_user
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)


# STEP 1: Send registration OTP

@router.post(
    "/send-otp",
    summary="Validate username/email and send registration OTP"
)
async def send_otp(
    payload: SendRegistrationOTPRequest,
    db: Session = Depends(get_db)
):
    return await send_registration_otp(db, payload)


# STEP 2: Verify registration OTP

@router.post(
    "/verify-otp",
    response_model=VerifyOTPResponse,
    summary="Verify registration OTP"
)
def verify_otp(
    payload: VerifyOTPRequest,
    db: Session = Depends(get_db)
):
    return verify_registration_otp(db, payload)


# STEP 3: Customer registration

@router.post(
    "/register",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Complete customer registration"
)
def register(
    payload: CustomerRegister,
    db: Session = Depends(get_db)
):
    return register_customer(db, payload)


# STEP 4: Customer login

@router.post(
    "/login",
    response_model=CustomerTokenResponse,
    summary="Customer login with username/email and password"
)
def login(
    payload: CustomerLogin,
    db: Session = Depends(get_db)
):
    return authenticate_customer(db, payload)


# STEP 5: Refresh access and refresh tokens

@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Generate new access and refresh tokens"
)
def refresh_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db)
):

    try:

        tokens = refresh_access_token(
        db=db,
        raw_refresh_token=payload.refresh_token,
        expected_subject_type="CUSTOMER"
    )

        if tokens is None:

            from fastapi import HTTPException

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )

        return tokens

    except Exception:

        db.rollback()

        logger.exception(
            "Customer token refresh failed"
        )

        raise


# STEP 6: Customer logout

@router.post(
    "/logout",
    summary="Logout customer and revoke refresh token"
)
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db)
):

    try:

        logout_user(
            db=db,
            raw_refresh_token=payload.refresh_token,
            expected_subject_type="CUSTOMER"
        )

        return {
            "message": "Logout successful"
        }

    except Exception:

        db.rollback()

        logger.exception(
            "Customer logout failed"
        )

        raise


# STEP 7: Forgot password - Send OTP

@router.post(
    "/forgot-password/send-otp",
    summary="Send OTP for password reset"
)
async def forgot_password_send_otp(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    return await send_password_reset_otp(db, payload.email)


# STEP 8: Forgot password - Reset password

@router.post(
    "/forgot-password/reset",
    summary="Reset password using OTP"
)
def forgot_password_reset(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    return reset_customer_password(db, payload)
