
import logging

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Query
)

from sqlalchemy.orm import Session

from db.session import get_db

from core.permissions import (
    AdminOnly,
    CustomerOnly,
    AuthenticatedUser,
    OptionalUser
)

from core.file_storage import (
    save_product_image,
    delete_product_image
)

from repositories import product_repository

from services import product_service

from schemas.product_schema import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductListResponse,
    ProductReviewCreate,
    ProductReviewListResponse
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/products",
    tags=["Products"]
)


# =========================================
# CREATE PRODUCT
# ADMIN ONLY
# =========================================

@router.post(
    "/",
    response_model=ProductResponse,
    status_code=201
)
def create_product(
    product_data: ProductCreate,
    current_admin: AdminOnly,
    db: Session = Depends(get_db)
):

    logger.info(
        "Admin creating a new product"
    )

    return product_service.create_product(
        db,
        product_data
    )


# =========================================
# GET ALL PRODUCTS
# ADMIN + CUSTOMER
# =========================================

@router.get(
    "/",
    response_model=ProductListResponse
)
def get_all_products(
    current_user: OptionalUser,
    page: int = Query(
        default=1,
        ge=1
    ),

    page_size: int = Query(
        default=20,
        ge=1,
        le=100
    ),

    db: Session = Depends(get_db)
):

    # In get_all_products (replace lines 105-107)
    is_admin = current_user is not None and current_user.get("role") == "ADMIN"

    return product_service.get_products(
        db,
        page=page,
        page_size=page_size,
        is_admin=is_admin
    )


# =========================================
# GET PRODUCT BY ID
# ADMIN + CUSTOMER
# =========================================

@router.get(
    "/{product_id}",
    response_model=ProductResponse
)
def get_product_by_id(
    product_id: int,

    current_user: OptionalUser,
    db: Session = Depends(get_db)
):

    is_admin = current_user is not None and current_user.get("role") == "ADMIN"

    return product_service.get_product(
        db,
        product_id,
        is_admin=is_admin
    )


# =========================================
# UPDATE PRODUCT
# ADMIN ONLY
# =========================================

@router.patch(
    "/{product_id}",
    response_model=ProductResponse
)
def update_product(
    product_id: int,
    update_data: ProductUpdate,
    current_admin: AdminOnly,
    db: Session = Depends(get_db)
):

    logger.info(
        "Admin updating product ID: %s",
        product_id
    )

    return product_service.update_product(
        db,
        product_id,
        update_data
    )


# =========================================
# DELETE PRODUCT
# ADMIN ONLY - SOFT DELETE
# =========================================

@router.delete(
    "/{product_id}"
)
def delete_product(
    product_id: int,
    current_admin: AdminOnly,
    db: Session = Depends(get_db)
):

    return product_service.deactivate_product(
        db,
        product_id
    )


# =========================================
# UPLOAD MULTIPLE PRODUCT IMAGES
# ADMIN ONLY
# =========================================

@router.post(
    "/{product_id}/images",
    status_code=201
)
async def upload_product_images(
    product_id: int,
    current_admin: AdminOnly,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):

    saved_paths = []

    try:

        product = (
            product_repository.get_product_by_id(
                db,
                product_id
            )
        )

        if not product:

            raise HTTPException(
                status_code=404,
                detail="Product not found"
            )

        if not files:

            raise HTTPException(
                status_code=400,
                detail="Please select images"
            )

        if len(files) > 10:

            raise HTTPException(
                status_code=400,
                detail="Maximum 10 images allowed per request"
            )

        existing_images = (
            product_repository.get_product_by_id(
                db,
                product_id
            ).images
        )

        existing_primary = any(
            image.is_primary
            for image in existing_images
        )

        image_records = []

        next_order = len(existing_images)

        for index, file in enumerate(files):

            image_path = await save_product_image(
                file
            )

            saved_paths.append(image_path)

            image_records.append(
                {
                    "image_url": image_path,
                    "display_order": next_order + index,
                    "is_primary": (
                        not existing_primary
                        and index == 0
                    )
                }
            )

        images = (
            product_repository.add_product_images(
                db,
                product_id,
                image_records
            )
        )

        logger.info(
            "Admin uploaded images for product %s",
            product_id
        )

        return {
            "message": "Product images uploaded successfully",
            "product_id": product_id,
            "images": [
                {
                    "id": image.id,
                    "image_url": image.image_url,
                    "display_order": image.display_order,
                    "is_primary": image.is_primary
                }
                for image in images
            ]
        }

    except HTTPException:

        db.rollback()

        for image_path in saved_paths:

            delete_product_image(image_path)

        raise

    except Exception:

        db.rollback()

        logger.exception(
            "Image upload failed for product %s",
            product_id
        )

        for image_path in saved_paths:

            delete_product_image(image_path)

        raise HTTPException(
            status_code=500,
            detail="Image upload failed"
        )
    finally:

        for file in files:

            if not file.close:

                await file.close()


# =========================================
# DELETE PRODUCT IMAGE
# ADMIN ONLY
# =========================================

@router.delete(
    "/{product_id}/images/{image_id}"
)
def delete_product_image_api(
    product_id: int,
    image_id: int,
    current_admin: AdminOnly,
    db: Session = Depends(get_db)
):

    product = (
        product_repository.get_product_by_id(
            db,
            product_id
        )
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    image = (
        product_repository.get_product_image_by_id(
            db,
            image_id
        )
    )

    if not image or image.product_id != product_id:

        raise HTTPException(
            status_code=404,
            detail="Product image not found"
        )

    image_path = image.image_url

    product_repository.delete_product_image_record(
        db,
        image
    )

    delete_product_image(
        image_path
    )

    return {
        "message": "Product image deleted successfully",
        "image_id": image_id
    }


# =========================================
# SET PRIMARY IMAGE
# ADMIN ONLY
# =========================================

@router.patch(
    "/{product_id}/images/{image_id}/primary"
)
def set_primary_image(
    product_id: int,
    image_id: int,
    current_admin: AdminOnly,
    db: Session = Depends(get_db)
):

    product = (
        product_repository.get_product_by_id(
            db,
            product_id
        )
    )

    if not product:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    image = (
        product_repository.get_product_image_by_id(
            db,
            image_id
        )
    )

    if not image or image.product_id != product_id:

        raise HTTPException(
            status_code=404,
            detail="Product image not found"
        )

    updated_image = (
        product_repository.set_primary_product_image(
            db,
            product_id,
            image_id
        )
    )

    return {
        "message": "Primary image updated successfully",
        "image_id": updated_image.id
    }


# =========================================
# CREATE / UPDATE CUSTOMER REVIEW
# CUSTOMER ONLY
# =========================================

@router.post(
    "/{product_id}/reviews"
)
def create_or_update_review(
    product_id: int,
    review_data: ProductReviewCreate,
    current_customer: CustomerOnly,
    db: Session = Depends(get_db)
):

    customer_id = current_customer["user_id"]

    return product_service.create_or_update_review(
        db,
        product_id,
        customer_id,
        review_data
    )


# =========================================
# GET PRODUCT REVIEWS
# ADMIN + CUSTOMER
# =========================================

@router.get(
    "/{product_id}/reviews",
    response_model=ProductReviewListResponse
)
def get_product_reviews(
    current_user: OptionalUser,

    product_id: int,

    page: int = Query(
        default=1,
        ge=1
    ),

    page_size: int = Query(
        default=20,
        ge=1,
        le=100
    ),
    db: Session = Depends(get_db)
):

    return product_service.get_reviews(
        db,
        product_id,
        page,
        page_size
    )
