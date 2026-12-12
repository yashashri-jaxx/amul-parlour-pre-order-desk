from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    field_validator,
    model_validator
)

from typing import Literal


# ==========================================
# 1. CUSTOMER REGISTRATION
# ==========================================

class RegisterRequest(BaseModel):

    full_name: str = Field(min_length=2, max_length=80)

    email: str = Field(
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    password: str = Field(min_length=8, max_length=64)

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 bytes")
        return value


# ==========================================
# 2. LOGIN
# ==========================================

class LoginRequest(BaseModel):

    email: str
    password: str


# ==========================================
# 3. USER RESPONSE
# ==========================================

class UserResponse(BaseModel):

    id: int
    full_name: str
    email: str
    role: str
    parlour_id: int | None

    model_config = ConfigDict(from_attributes=True)


  # ==========================================
# ORDER ITEM REQUEST
# ==========================================

class OrderItemCreate(BaseModel):

    product_id: int

    quantity: int = Field(
        ge=1,
        le=5
    )

  # ==========================================
# ORDER CREATION REQUEST
# ==========================================

class OrderCreate(BaseModel):

    parlour_id: int

    pickup_slot: Literal[
        "09:00",
        "11:00",
        "13:00",
        "16:00",
        "18:00"
    ]

    items: list[OrderItemCreate] = Field(
        min_length=1,
        max_length=6
    )

    @model_validator(mode="after")
    def check_duplicate_products(self):

        product_ids = [
            item.product_id
            for item in self.items
        ]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError(
                "Duplicate product IDs are not allowed"
            )

        return self

 # ==========================================
# ORDER STATUS UPDATE REQUEST
# ==========================================

class OrderStatusUpdate(BaseModel):

    status: Literal[
        "accepted",
        "preparing",
        "ready",
        "collected",
        "cancelled"
    ]    

 
# ==========================================
# COMPLAINT CREATION REQUEST
# ==========================================

class ComplaintCreate(BaseModel):

    parlour_id: int

    text: str = Field(
        min_length=5,
        max_length=2000
    )


# ==========================================
# COMPLAINT RESPONSE
# ==========================================

class ComplaintResponse(BaseModel):

    id: int
    customer_id: int
    parlour_id: int
    text: str
    category: str
    priority: str
    sentiment: str
    summary: str
    needs_review: bool

    model_config = ConfigDict(from_attributes=True)

   
# ==========================================
# PRODUCT SCHEMAS
# ==========================================

class ProductCreate(BaseModel):
    parlour_id: int
    name: str = Field(min_length=2, max_length=100)
    category: str
    price_inr: int = Field(gt=0)
    stock: int = Field(ge=0)


class ProductUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    price_inr: int | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)


class ProductResponse(BaseModel):
    id: int
    parlour_id: int
    name: str
    category: str
    price_inr: int
    stock: int

    model_config = ConfigDict(from_attributes=True)
 
      