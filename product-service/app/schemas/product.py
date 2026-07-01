import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    price: Decimal = Field(ge=0, decimal_places=2)
    stock_quantity: int = Field(default=0, ge=0)
    category_id: uuid.UUID


class ProductUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    price: Decimal = Field(ge=0, decimal_places=2)
    category_id: uuid.UUID
    is_active: bool = True


class StockAdjustment(BaseModel):
    delta: int


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    price: Decimal
    stock_quantity: int
    category_id: uuid.UUID
    is_active: bool
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    total_count: int
    page: int
    page_size: int
    items: list[ProductResponse]
