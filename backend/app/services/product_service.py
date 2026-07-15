from sqlalchemy.orm import Session

from app.models.product import Product


def process_product(url: str, db: Session):

    # Create Product object
    product = Product(
        product_url=url
    )

    # Save to database
    db.add(product)
    db.commit()
    db.refresh(product)

    return {
        "success": True,
        "message": "URL Saved Successfully",
        "id": product.id,
        "url": product.product_url
    }