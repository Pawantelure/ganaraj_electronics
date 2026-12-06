from datetime import datetime
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    model_validator
)


# Customer registration request (Submitted after OTP verification in UI)
class CustomerRegister(BaseModel):

    full_name: str = Field(
        min_length=3,
        max_length=150
    )

    username: str = Field(
        min_length=3,
        max_length=50
    )

    email: EmailStr

    phone_number: str = Field(
        min_length=10,
        max_length=15
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )

    confirm_password: str

    @model_validator(mode="after")
    def validate_password(self):

        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")

        return self


# Customer login request
class CustomerLogin(BaseModel):

    identifier: str = Field(
        min_length=3,
        max_length=150,
        description="Email address or username"
    )

    password: str = Field(
        min_length=8,
        max_length=128
    )


# Customer profile update request
class CustomerProfileUpdate(BaseModel):

    full_name: str | None = Field(
        default=None,
        min_length=3,
        max_length=150
    )

    phone_number: str | None = Field(
        default=None,
        min_length=10,
        max_length=15
    )


# Customer change password request
class CustomerChangePassword(BaseModel):

    current_password: str = Field(
        min_length=8,
        max_length=128
    )

    new_password: str = Field(
        min_length=8,
        max_length=128
    )

    confirm_new_password: str

    @model_validator(mode="after")
    def validate_new_password(self):

        if self.new_password != self.confirm_new_password:
            raise ValueError("New passwords do not match")

        if self.current_password == self.new_password:
            raise ValueError("New password cannot be the same as current password")

        return self


# Forgot password request
class ForgotPasswordRequest(BaseModel):

    email: EmailStr


# Reset password request
class ResetPasswordRequest(BaseModel):

    email: EmailStr

    otp: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^\d{6}$"
    )

    new_password: str = Field(
        min_length=8,
        max_length=128
    )

    confirm_new_password: str

    @model_validator(mode="after")
    def validate_new_password(self):

        if self.new_password != self.confirm_new_password:
            raise ValueError("New passwords do not match")

        return self


# Customer response
class CustomerResponse(BaseModel):

    id: int
    full_name: str
    username: str
    email: EmailStr
    phone_number: str
    is_email_verified: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# Detailed customer profile response
class CustomerDetailResponse(CustomerResponse):

    created_at: datetime | None = None
    updated_at: datetime | None = None


# Customer token response
class CustomerTokenResponse(BaseModel):

    message: str
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    customer: CustomerResponse