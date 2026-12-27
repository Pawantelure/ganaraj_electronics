import logging
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from fastapi import FastAPI

from core.config import settings
from core.logging_config import setup_logging
from fastapi.openapi.utils import get_openapi

# from db.session import SessionLocal

from db.init_db import init_db

# from services.admin_auth import create_initial_admin
from fastapi.middleware.cors import CORSMiddleware


from routers import admin_auth, customer, customer_auth, product_router, enquiries


setup_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Electronics Store API starting")

    # Initialize database tables
    init_db()

    yield

    logger.info("Electronics Store API shutting down")



app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    description="Electronics Store E-commerce Backend",
    version="1.0.0",
    lifespan=lifespan
)

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )

    # Fix Swagger UI file upload rendering for OpenAPI 3.1
    schemas = openapi_schema.get("components", {}).get("schemas", {})
    for schema in schemas.values():
        for prop in schema.get("properties", {}).values():
            items = prop.get("items")
            if isinstance(items, dict) and items.get("contentMediaType") == "application/octet-stream":
                items["format"] = "binary"
            elif prop.get("contentMediaType") == "application/octet-stream":
                prop["format"] = "binary"

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# BASE_DIR = Path(__file__).resolve().parent

# UPLOAD_DIR = BASE_DIR / "uploads"

# UPLOAD_DIR.mkdir(
#     parents=True,
#     exist_ok=True
# )

# app.mount(
#     "/uploads",
#     StaticFiles(
#         directory=str(UPLOAD_DIR)
#     ),
#     name="uploads"
# )

app.include_router(product_router.router)
app.include_router(admin_auth.router)
app.include_router(customer_auth.router)
app.include_router(customer.router)
app.include_router(enquiries.router)


# Add right after app = FastAPI(...)
app.add_middleware(
    CORSMiddleware,
    # allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origins=["https://ganaraj-electronics-frontend-sandy.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/health")
def health_check():

    logger.info("Health check requested")

    return {
        "status": "healthy",
        "application": settings.APP_NAME,
    }
    
@app.get("/")
def root():
    return {
        "message": "Welcome to Ganaraj Electronics API",
        "status": "running",
        "docs": "/docs"
    }