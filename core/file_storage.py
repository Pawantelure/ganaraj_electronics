
import logging
import uuid

from pathlib import Path

from fastapi import UploadFile, HTTPException


logger = logging.getLogger(__name__)


BASE_DIR = Path(__file__).resolve().parent.parent

PRODUCT_UPLOAD_DIR = BASE_DIR / "uploads" / "products"

PRODUCT_UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)


ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp"
}

MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


async def save_product_image(
    file: UploadFile
) -> str:

    try:

        original_filename = file.filename or ""

        extension = Path(original_filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Only JPG, JPEG, PNG and WEBP "
                    "images are allowed"
                )
            )

        content = await file.read()

        if not content:

            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty"
            )

        if len(content) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=400,
                detail="Image size must not exceed 5 MB"
            )

        unique_filename = (
            f"{uuid.uuid4().hex}{extension}"
        )

        file_path = (
            PRODUCT_UPLOAD_DIR / unique_filename
        )

        with open(file_path, "wb") as image_file:

            image_file.write(content)

        image_path = (
            f"/uploads/products/{unique_filename}"
        )

        logger.info(
            "Product image saved: %s",
            unique_filename
        )

        return image_path

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Error saving product image"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to save image"
        )

    finally:

        await file.close()


def delete_product_image(
    image_path: str
) -> bool:

    try:

        filename = Path(image_path).name

        file_path = (
            PRODUCT_UPLOAD_DIR / filename
        )

        if file_path.exists():

            file_path.unlink()

            logger.info(
                "Product image deleted: %s",
                filename
            )

            return True

        logger.warning(
            "Image file not found: %s",
            filename
        )

        return False

    except Exception:

        logger.exception(
            "Failed to delete image: %s",
            image_path
        )

        return False
