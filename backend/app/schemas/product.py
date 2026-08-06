from pydantic import BaseModel


class ProductURL(BaseModel):
    url: str
    checked_at: str | None = None


class ProductResponse(BaseModel):
    success: bool
    message: str
    id: int
    url: str


class ImageText(BaseModel):
    text: str
