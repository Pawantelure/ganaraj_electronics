from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class EnquiryCreate(BaseModel):

    product_id: int = Field(gt=0)
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=5, max_length=5000)


class EnquiryReplyRequest(BaseModel):

    admin_reply: str = Field(min_length=2, max_length=5000)


class EnquiryResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    customer_id: int
    subject: str
    message: str
    status: str
    admin_reply: str | None = None
    replied_by_admin_id: int | None = None
    replied_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class EnquiryListResponse(BaseModel):

    total: int
    page: int
    page_size: int
    enquiries: list[EnquiryResponse]