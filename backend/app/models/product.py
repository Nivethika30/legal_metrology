from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import Text
from sqlalchemy import DateTime
from sqlalchemy import JSON
from sqlalchemy.sql import func

from app.database.database import Base


class Product(Base):

    __tablename__ = "products"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    product_url = Column(
        Text,
        nullable=False,
    )

    # Retain exactly what the user submitted, independently of any canonical
    # URL used internally for scraping and duplicate detection.
    submitted_url = Column(Text, nullable=True)

    # A snapshot of the structured declarations used for this compliance run.
    extracted_data = Column(
        JSON,
        nullable=True,
    )

    report_data = Column(JSON, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
