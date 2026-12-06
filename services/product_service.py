
import logging

from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException

from repositories import product_repository as repository


logger = logging.getLogger(__name__)


# =========================================
# PRICE CALCULATIONS
# =========================================

def calculate_selling_price(
    mrp: Decimal,
    offer_percentage: Decimal
) -> Decimal:

    discount = (
        mrp * offer_percentage / Decimal("100")
    )

    selling_price = mrp - discount

    return selling_price.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


def calculate_discount_amount(
    mrp: Decimal,
    offer_percentage: Decimal
) -> Decimal:

    discount = (
        mrp * offer_percentage / Decimal("100")
    )

    return discount.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# =========================================
# RESPONSE FORMATTER
# =========================================

def format_product(
    db,
    product
):

    average_rating, review_count = (
        repository.get_rating_statistics(
            db,
            product.id
        )
    )

    selling_price = calculate_selling_price(
        Decimal(product.mrp),
        Decimal(product.offer_percentage)
    )

    discount_amount = calculate_discount_amount(
        Decimal(product.mrp),
        Decimal(product.offer_percentage)
    )

    return {
        "id": product.id,
        "sku": product.sku,
        "name": product.name,
        "brand": product.brand,
        "category": product.category,
        "description": product.description,
        "specifications": product.specifications or {},
        "mrp": product.mrp,
        "offer_percentage": product.offer_percentage,
        "selling_price": selling_price,
        "discount_amount": discount_amount,
        "stock_quantity": product.stock_quantity,
        "is_active": product.is_active,
        "average_rating": average_rating,
        "review_count": review_count,
        "images": product.images,
        "created_at": product.created_at,
        "updated_at": product.updated_at
    }


# =========================================
# CREATE PRODUCT
# =========================================

def create_product(
    db,
    product_data
):

    data = product_data.model_dump()

    sku = data["sku"].strip()

    existing_product = (
        repository.get_product_by_sku(
            db,
            sku
        )
    )

    if existing_product:

        raise HTTPException(
            status_code=409,
            detail="Product with this SKU already exists"
        )

    data["sku"] = sku

    data["name"] = data["name"].strip()

    data["brand"] = data["brand"].strip()

    data["category"] = data["category"].strip()

    product = repository.create_product(
        db,
        data
    )

    logger.info(
        "Product created successfully: %s",
        product.id
    )

    return format_product(
        db,
        product
    )


# =========================================
# GET SINGLE PRODUCT
# =========================================

def get_product(
    db,
    product_id: int,
    is_admin: bool = False
):

    product = repository.get_product_by_id(
        db,
        product_id
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    if not is_admin and not product.is_active:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return format_product(
        db,
        product
    )


# =========================================
# GET PRODUCTS
# =========================================

def get_products(
    db,
    page: int = 1,
    page_size: int = 20,
    is_admin: bool = False
):

    skip = (
        page - 1
    ) * page_size

    total, products = (
        repository.get_all_products(
            db,
            skip=skip,
            limit=page_size,
            active_only=not is_admin
        )
    )

    formatted_products = []

    for product in products:

        formatted_products.append(
            format_product(
                db,
                product
            )
        )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "products": formatted_products
    }


# =========================================
# UPDATE PRODUCT
# =========================================

def update_product(
    db,
    product_id: int,
    update_data
):

    product = repository.get_product_by_id(
        db,
        product_id
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    data = update_data.model_dump(
        exclude_unset=True
    )

    if not data:

        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    for key, value in data.items():

        if value is None:

            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null"
            )

    if "sku" in data:

        data["sku"] = data["sku"].strip()

        existing_product = (
            repository.get_product_by_sku(
                db,
                data["sku"]
            )
        )

        if (
            existing_product
            and existing_product.id != product_id
        ):

            raise HTTPException(
                status_code=409,
                detail="SKU already exists"
            )

    for field in [
        "name",
        "brand",
        "category"
    ]:

        if field in data:

            data[field] = data[field].strip()

    updated_product = (
        repository.update_product(
            db,
            product,
            data
        )
    )

    return format_product(
        db,
        updated_product
    )


# =========================================
# DEACTIVATE PRODUCT
# =========================================

def deactivate_product(
    db,
    product_id: int
):

    product = repository.get_product_by_id(
        db,
        product_id
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    if not product.is_active:

        raise HTTPException(
            status_code=400,
            detail="Product is already deactivated"
        )

    repository.deactivate_product(
        db,
        product
    )

    logger.info(
        "Product deactivated: %s",
        product_id
    )

    return {
        "message": "Product deactivated successfully",
        "product_id": product_id
    }


# =========================================
# REVIEWS
# =========================================

def create_or_update_review(
    db,
    product_id: int,
    customer_id: int,
    review_data
):

    product = repository.get_product_by_id(
        db,
        product_id
    )

    if not product or not product.is_active:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    data = review_data.model_dump()

    existing_review = (
        repository.get_customer_review(
            db,
            product_id,
            customer_id
        )
    )

    if existing_review:

        review = repository.update_review(
            db,
            existing_review,
            data
        )

        message = "Review updated successfully"

    else:

        data["product_id"] = product_id

        data["customer_id"] = customer_id

        review = repository.create_review(
            db,
            data
        )

        message = "Review submitted successfully"

    logger.info(
        "Customer %s submitted/updated review for product %s",
        customer_id,
        product_id
    )

    return {
        "message": message,
        "review": review
    }


def get_reviews(
    db,
    product_id: int,
    page: int = 1,
    page_size: int = 20
):

    product = repository.get_product_by_id(
        db,
        product_id
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    skip = (
        page - 1
    ) * page_size

    total, reviews = (
        repository.get_product_reviews(
            db,
            product_id,
            skip=skip,
            limit=page_size
        )
    )

    average_rating, review_count = (
        repository.get_rating_statistics(
            db,
            product_id
        )
    )

    return {
        "total": total,
        "average_rating": average_rating,
        "reviews": reviews
    }
