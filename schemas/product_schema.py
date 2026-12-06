
from datetime import datetime
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field
)


# -------------------------
# Product Create
# -------------------------

class ProductCreate(BaseModel):

    sku: str = Field(
        min_length=1,
        max_length=100
    )

    name: str = Field(
        min_length=1,
        max_length=255
    )

    brand: str = Field(
        min_length=1,
        max_length=100
    )

    category: str = Field(
        min_length=1,
        max_length=100
    )

    description: str | None = None

    specifications: dict = Field(
        default_factory=dict
    )

    mrp: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    offer_percentage: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2
    )

    stock_quantity: int = Field(
        default=0,
        ge=0
    )


# -------------------------
# Product Update
# -------------------------

class ProductUpdate(BaseModel):

    sku: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=255
    )

    brand: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    category: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    description: str | None = None

    specifications: dict | None = None

    mrp: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    offer_percentage: Decimal | None = Field(
        default=None,
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2
    )

    stock_quantity: int | None = Field(
        default=None,
        ge=0
    )

    is_active: bool | None = None


# -------------------------
# Product Image Response
# -------------------------

class ProductImageResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int

    image_url: str

    display_order: int

    is_primary: bool


# -------------------------
# Product Response
# -------------------------

class ProductResponse(BaseModel):

    id: int

    sku: str

    name: str

    brand: str

    category: str

    description: str | None

    specifications: dict

    mrp: Decimal

    offer_percentage: Decimal

    selling_price: Decimal

    discount_amount: Decimal

    stock_quantity: int

    is_active: bool

    average_rating: float

    review_count: int

    images: list[ProductImageResponse]

    created_at: datetime

    updated_at: datetime


# -------------------------
# Product List Response
# -------------------------

class ProductListResponse(BaseModel):

    total: int

    page: int

    page_size: int

    products: list[ProductResponse]


# -------------------------
# Image Upload Response
# -------------------------

class ProductImageUploadResponse(BaseModel):

    message: str

    product_id: int

    images: list[ProductImageResponse]


# -------------------------
# Review Create / Update
# -------------------------

class ProductReviewCreate(BaseModel):

    rating: int = Field(
        ge=1,
        le=5
    )

    comment: str | None = Field(
        default=None,
        max_length=5000
    )


# -------------------------
# Review Response
# -------------------------

class ProductReviewResponse(BaseModel):

    id: int

    product_id: int

    customer_id: int

    rating: int

    comment: str | None

    created_at: datetime

    updated_at: datetime


# -------------------------
# Review List Response
# -------------------------

class ProductReviewListResponse(BaseModel):

    total: int

    average_rating: float

    reviews: list[ProductReviewResponse]
