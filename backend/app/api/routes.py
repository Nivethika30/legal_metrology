from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.schemas.product import ProductURL
from app.services.product_service import process_product
from app.database.dependencies import get_db

router = APIRouter()


@router.post("/upload-url")
def upload_url(
    data: ProductURL,
    db: Session = Depends(get_db)
):

    return process_product(data.url, db)