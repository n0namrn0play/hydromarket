"""Pydantic-схемы запросов и ответов API (совместимо с Python 3.9)."""
from __future__ import annotations

import re
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ProductOut(BaseModel):
    id: str
    name: str
    description: str
    category: str
    price: float
    image: Optional[str] = None
    badge: str = ""
    source: str = "demo"


class CatalogResponse(BaseModel):
    products: List[ProductOut]


class ImportIn(BaseModel):
    html: str = Field(min_length=1, max_length=1_000_000)


class ImportOut(BaseModel):
    imported: int


class OrderItemIn(BaseModel):
    id: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=1, le=20)


class OrderIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=1, max_length=30)
    items: List[OrderItemIn] = Field(min_length=1, max_length=20)

    @field_validator("name")
    @classmethod
    def _name_strip(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Укажите имя")
        return value

    @field_validator("phone")
    @classmethod
    def _phone_check(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if not 10 <= len(digits) <= 15:
            raise ValueError("Телефон должен содержать 10–15 цифр")
        return value.strip()


class OrderItemOut(BaseModel):
    id: str
    name: str
    price: float
    quantity: int


class OrderOut(BaseModel):
    id: int
    number: int
    customer_name: str
    phone: str
    total: float
    created_at: str
    items: List[OrderItemOut]


class OrdersResponse(BaseModel):
    orders: List[OrderOut]