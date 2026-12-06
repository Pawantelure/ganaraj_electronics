from db.base import Base
from db.session import engine

# import models
from models.admin import Admin
from models.customer import Customer
from models.email_verification import EmailVerification

from models.product import Product
from models.product_image import ProductImage
from models.product_review import ProductReview
from models.enquiry import Enquiry


def init_db():
    Base.metadata.create_all(bind=engine)