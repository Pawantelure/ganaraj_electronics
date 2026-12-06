from pydantic import BaseModel, EmailStr, Field


# Request schema for sending registration OTP (checks username and email upfront)
class SendRegistrationOTPRequest(BaseModel):

    full_name: str = Field(
        min_length=3,
        max_length=150
    )

    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr


# Request schema for verifying OTP
class VerifyOTPRequest(BaseModel):

    email: EmailStr

    otp: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$"
    )


# Response schema after successful OTP verification (No token needed)
class VerifyOTPResponse(BaseModel):

    message: str
    is_verified: bool = True