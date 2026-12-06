
import logging

from fastapi import (
    APIRouter,
    Depends,
    status
)

from sqlalchemy.orm import Session

from db.session import get_db

from schemas.admin import (
    AdminRegister,
    AdminLogin,
    AdminTokenResponse,
    AdminForgotPasswordRequest,
    AdminResetPasswordRequest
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

from services.admin_auth import (
    send_admin_registration_otp,
    verify_admin_registration_otp,
    register_admin,
    authenticate_admin,
    send_admin_password_reset_otp,
    reset_admin_password
)

from services.token_service import (
    refresh_access_token,
    logout_user
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/admin/auth",
    tags=["Admin Authentication"]
)


# STEP 1: Send Admin Registration OTP

@router.post(
    "/send-otp",
    summary="Send Admin registration OTP"
)
async def send_otp(
    payload: SendRegistrationOTPRequest,
    db: Session = Depends(get_db)
):

    return await send_admin_registration_otp(
        db,
        payload
    )


# STEP 2: Verify Admin Registration OTP

@router.post(
    "/verify-otp",
    response_model=VerifyOTPResponse,
    summary="Verify Admin registration OTP"
)
def verify_otp(
    payload: VerifyOTPRequest,
    db: Session = Depends(get_db)
):

    return verify_admin_registration_otp(
        db,
        payload
    )


# STEP 3: Admin Registration

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Register new Admin"
)
def register(
    payload: AdminRegister,
    db: Session = Depends(get_db)
):

    admin = register_admin(
        db,
        payload
    )

    return {
        "message": "Admin registered successfully",
        "admin": admin
    }


# STEP 4: Admin Login

@router.post(
    "/login",
    response_model=AdminTokenResponse,
    summary="Admin login"
)
def login(
    payload: AdminLogin,
    db: Session = Depends(get_db)
):

    return authenticate_admin(
        db,
        payload
    )


# STEP 5: Refresh Admin Tokens

@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh Admin access and refresh tokens"
)
def refresh_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db)
):

    try:

        tokens = refresh_access_token(
            db=db,
            raw_refresh_token=payload.refresh_token,
            expected_subject_type="ADMIN"
        )

        if tokens is None:

            from fastapi import HTTPException

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired Admin refresh token"
            )

        return tokens

    except Exception:

        db.rollback()

        logger.exception("Admin token refresh failed")

        raise


# STEP 6: Admin Logout

@router.post(
    "/logout",
    summary="Admin logout"
)
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db)
):

    try:

        result = logout_user(
            db=db,
            raw_refresh_token=payload.refresh_token,
            expected_subject_type="ADMIN"
        )

        if not result:

            from fastapi import HTTPException

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid Admin refresh token"
            )

        return {
            "message": "Admin logout successful"
        }

    except Exception:

        db.rollback()

        logger.exception("Admin logout failed")

        raise


# STEP 7: Forgot Password - Send OTP

@router.post(
    "/forgot-password/send-otp",
    summary="Send Admin password reset OTP"
)
async def forgot_password_send_otp(
    payload: AdminForgotPasswordRequest,
    db: Session = Depends(get_db)
):

    return await send_admin_password_reset_otp(
        db,
        payload.email
    )


# STEP 8: Forgot Password - Reset Password

@router.post(
    "/forgot-password/reset",
    summary="Reset Admin password using OTP"
)
def forgot_password_reset(
    payload: AdminResetPasswordRequest,
    db: Session = Depends(get_db)
):

    return reset_admin_password(
        db,
        payload
    )
