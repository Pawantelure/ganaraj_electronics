import logging
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from core.config import settings

logger = logging.getLogger(__name__)

engine = create_engine(      # Engine सांगतो की कोणत्या database शी connect व्हायचे, तर Session database सोबत काम करण्यासाठी transaction management करते.
    settings.DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,                 # याचा अर्थ आपण या session factory ला कोणत्या database engine सोबत जोडायचे ते सांगत आहोत. ex- above engine var
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()