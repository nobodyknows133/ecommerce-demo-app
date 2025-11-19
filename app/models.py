"""
Data models for the ecommerce API.
"""
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from enum import Enum


class Item(BaseModel):
    """Represents a product item."""
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "id": "item-001",
            "name": "Laptop",
            "price": 999.99,
            "quantity": 1
        }
    })
    
    id: str = Field(..., description="Unique item identifier")
    name: str = Field(..., description="Item name")
    price: float = Field(..., gt=0, description="Item price (must be positive)")
    quantity: int = Field(..., gt=0, description="Quantity to add to cart")


class CartItem(BaseModel):
    """Represents an item in the cart."""
    item_id: str = Field(..., description="Item identifier")
    name: str = Field(..., description="Item name")
    price: float = Field(..., description="Item price")
    quantity: int = Field(..., description="Quantity in cart")


class Cart(BaseModel):
    """Represents a shopping cart."""
    user_id: str
    items: List[CartItem] = []
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class DiscountCodeStatus(str, Enum):
    """Status of a discount code."""
    AVAILABLE = "available"
    USED = "used"
    PENDING = "pending"  # Generated but not yet available (waiting for nth order)


class DiscountCode(BaseModel):
    """Represents a discount code."""
    code: str = Field(..., description="Discount code string")
    discount_percentage: float = Field(10.0, description="Discount percentage")
    status: DiscountCodeStatus = Field(DiscountCodeStatus.PENDING, description="Code status")
    created_at: datetime = Field(default_factory=datetime.now, description="Creation timestamp")
    used_at: Optional[datetime] = Field(None, description="Timestamp when code was used")
    used_by_order_id: Optional[str] = Field(None, description="Order ID that used this code")


class Order(BaseModel):
    """Represents an order."""
    id: str
    user_id: str
    items: List[CartItem]
    subtotal: float
    discount_code: Optional[str] = None
    discount_amount: float = 0.0
    total: float
    created_at: datetime = Field(default_factory=datetime.now)


class CheckoutRequest(BaseModel):
    """Request model for checkout."""
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "user_id": "user1",
            "discount_code": "SAVE10-WELCOME"
        }
    })
    
    user_id: str = Field(..., description="User identifier")
    discount_code: Optional[str] = Field(None, description="Optional discount code to apply")


class AddToCartRequest(BaseModel):
    """Request model for adding items to cart."""
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "user_id": "user1",
            "item": {
                "id": "item-001",
                "name": "Laptop",
                "price": 999.99,
                "quantity": 1
            }
        }
    })
    
    user_id: str = Field(..., description="User identifier")
    item: Item = Field(..., description="Item to add to cart")


class AdminStats(BaseModel):
    """Statistics for admin dashboard."""
    total_items_purchased: int
    total_purchase_amount: float
    discount_codes: List[DiscountCode]
    total_discount_amount: float

