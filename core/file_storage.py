import logging
from pathlib import Path

from fastapi import HTTPException, UploadFile


logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
}

ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}

MAX_FILE_SIZE = 5 * 1024 * 1024


async def read_product_image(file: UploadFile) -> tuple[bytes, str]:
    try:
        original_filename = file.filename or ""
        extension = Path(original_filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Only JPG, JPEG, PNG and WEBP images are allowed",
            )

        content_type = (file.content_type or "").lower()
        if content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Invalid image content type",
            )

        content = await file.read()

        if not content:
            raise HTTPException(status_code=400, detail="Uploaded image is empty")

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail="Image size must not exceed 5 MB",
            )

        return content, content_type

    except HTTPException:
        raise
    except Exception:
        logger.exception("Error reading product image")
        raise HTTPException(status_code=500, detail="Unable to read image")
    finally:
        await file.close()
