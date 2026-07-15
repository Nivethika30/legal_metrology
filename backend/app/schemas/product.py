from pydantic import BaseModel


class ProductURL(BaseModel):
    url: str


class ProductResponse(BaseModel):
    success: bool
    message: str
    id: int
    url: str