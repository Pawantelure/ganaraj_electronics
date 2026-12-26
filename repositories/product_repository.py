
import logging

from sqlalchemy.orm import Session, selectinload

from sqlalchemy import func

from models.product import Product
from models.product_image import ProductImage
from models.product_review import ProductReview


logger = logging.getLogger(__name__)


# =========================================
# PRODUCT CRUD
# =========================================

def create_product(
    db: Session,
    product_data: dict
):

    try:

        product = Product(**product_data)

        db.add(product)

        db.commit()

        db.refresh(product)

        logger.info(
            "Product created. Product ID: %s",
            product.id
        )

        return product

    except Exception:

        db.rollback()

        logger.exception(
            "Database error while creating product"
        )

        raise


def get_product_by_id(
    db: Session,
    product_id: int
):

    return (
        db.query(Product)
        .options(
            selectinload(Product.images)
        )
        .filter(Product.id == product_id)
        .first()
    )


def get_product_by_sku(
    db: Session,
    sku: str
):

    return (
        db.query(Product)
        .filter(Product.sku == sku)
        .first()
    )


def get_all_products(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    active_only: bool = False
):

    query = db.query(Product)

    if active_only:

        query = query.filter(
            Product.is_active == True
        )

    total = query.count()

    products = (
        query
        .options(
            selectinload(Product.images)
        )
        .order_by(Product.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return total, products


def update_product(
    db: Session,
    product: Product,
    update_data: dict
):

    try:

        for key, value in update_data.items():

            setattr(
                product,
                key,
                value
            )

        db.commit()

        db.refresh(product)

        logger.info(
            "Product updated. Product ID: %s",
            product.id
        )

        return product

    except Exception:

        db.rollback()

        logger.exception(
            "Database error while updating product"
        )

        raise


def delete_product(
    db: Session,
    product: Product
):

    try:
        product_id = product.id
        db.delete(product)
        db.commit()

        logger.info(
            "Product deleted. Product ID: %s",
            product_id
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Error deleting product"
        )

        raise


# =========================================
# PRODUCT IMAGES
# =========================================

def add_product_images(
    db: Session,
    product_id: int,
    images_data: list[dict]
):

    try:

        images = []

        for image_data in images_data:

            image = ProductImage(
                product_id=product_id,
                image_url="/",
                image_data=image_data["image_data"],
                content_type=image_data["content_type"],
                display_order=image_data["display_order"],
                is_primary=image_data["is_primary"]
            )

            db.add(image)

            images.append(image)

        db.commit()

        for image in images:

            db.refresh(image)
            image.image_url = (
                f"/products/{product_id}/images/{image.id}"
            )

        db.commit()

        for image in images:

            db.refresh(image)

        logger.info(
            "%s images added to product %s",
            len(images),
            product_id
        )

        return images

    except Exception:

        db.rollback()

        logger.exception(
            "Error saving product images to database"
        )

        raise


def get_product_image_by_id(
    db: Session,
    image_id: int
):

    return (
        db.query(ProductImage)
        .filter(ProductImage.id == image_id)
        .first()
    )


def delete_product_image_record(
    db: Session,
    image: ProductImage
):

    try:

        db.delete(image)

        db.commit()

        logger.info(
            "Product image record deleted. Image ID: %s",
            image.id
        )

    except Exception:

        db.rollback()

        logger.exception(
            "Error deleting product image record"
        )

        raise


def set_primary_product_image(
    db: Session,
    product_id: int,
    image_id: int
):

    try:

        images = (
            db.query(ProductImage)
            .filter(
                ProductImage.product_id == product_id
            )
            .all()
        )

        target_image = None

        for image in images:

            image.is_primary = (
                image.id == image_id
            )

            if image.id == image_id:

                target_image = image

        if target_image is None:

            raise ValueError(
                "Image does not belong to this product"
            )

        db.commit()

        db.refresh(target_image)

        logger.info(
            "Primary image updated for product %s",
            product_id
        )

        return target_image

    except Exception:

        db.rollback()

        logger.exception(
            "Error setting primary product image"
        )

        raise


# =========================================
# PRODUCT REVIEWS
# =========================================

def get_customer_review(
    db: Session,
    product_id: int,
    customer_id: int
):

    return (
        db.query(ProductReview)
        .filter(
            ProductReview.product_id == product_id,
            ProductReview.customer_id == customer_id
        )
        .first()
    )


def create_review(
    db: Session,
    review_data: dict
):

    try:

        review = ProductReview(**review_data)

        db.add(review)

        db.commit()

        db.refresh(review)

        logger.info(
            "Review created for product %s by customer %s",
            review.product_id,
            review.customer_id
        )

        return review

    except Exception:

        db.rollback()

        logger.exception(
            "Error creating product review"
        )

        raise


def update_review(
    db: Session,
    review: ProductReview,
    update_data: dict
):

    try:

        for key, value in update_data.items():

            setattr(
                review,
                key,
                value
            )

        db.commit()

        db.refresh(review)

        logger.info(
            "Review updated. Review ID: %s",
            review.id
        )

        return review

    except Exception:

        db.rollback()

        logger.exception(
            "Error updating review"
        )

        raise


def get_product_reviews(
    db: Session,
    product_id: int,
    skip: int = 0,
    limit: int = 20
):

    query = (
        db.query(ProductReview)
        .filter(
            ProductReview.product_id == product_id
        )
    )

    total = query.count()

    reviews = (
        query
        .order_by(ProductReview.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return total, reviews


def get_rating_statistics(
    db: Session,
    product_id: int
):

    result = (
        db.query(
            func.avg(ProductReview.rating),
            func.count(ProductReview.id)
        )
        .filter(
            ProductReview.product_id == product_id
        )
        .first()
    )

    average_rating = result[0] or 0

    review_count = result[1] or 0

    return (
        round(float(average_rating), 2),
        review_count
    )
