"""Pydantic request/response schemas for the API."""
from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models import UserRole, OrderStatus, PaymentStatus


# ---------- Users / Auth ----------

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=100)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("password must contain at least one digit")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ---------- Categories ----------

class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None


class CategoryOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


# ---------- Products ----------

class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    price: float = Field(gt=0)
    inventory_count: int = Field(ge=0)
    category_id: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    price: Optional[float] = Field(default=None, gt=0)
    inventory_count: Optional[int] = Field(default=None, ge=0)
    category_id: Optional[str] = None
    is_active: Optional[bool] = None


class ProductOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    price: float
    inventory_count: int
    category_id: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ProductListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[ProductOut]


# ---------- Cart ----------

class CartItemCreate(BaseModel):
    product_id: str
    quantity: int = Field(gt=0, le=1000)


class CartItemUpdate(BaseModel):
    quantity: int = Field(gt=0, le=1000)


class CartItemOut(BaseModel):
    id: str
    product_id: str
    quantity: int
    unit_price: float
    line_total: float

    class Config:
        from_attributes = True


class CartOut(BaseModel):
    items: List[CartItemOut]
    total: float


# ---------- Orders ----------

class OrderCreate(BaseModel):
    """Creates an order from the current contents of the caller's cart."""
    pass


class OrderItemOut(BaseModel):
    product_id: str
    quantity: int
    unit_price: float

    class Config:
        from_attributes = True


class OrderOut(BaseModel):
    id: str
    user_id: str
    status: OrderStatus
    total_amount: float
    created_at: datetime
    items: List[OrderItemOut]

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


# ---------- Payments ----------

class PaymentCreate(BaseModel):
    order_id: str
    card_number: str = Field(min_length=12, max_length=19)
    idempotency_key: str = Field(min_length=8, max_length=64)


class PaymentOut(BaseModel):
    id: str
    order_id: str
    amount: float
    status: PaymentStatus
    provider_reference: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ---------- Errors ----------

class ErrorResponse(BaseModel):
    detail: str
