"""Pydantic schemas for categories, products, variants, images, and inventory."""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CategoryBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    display_order: int = 0
    is_active: bool = True


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    slug: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    display_order: Optional[int] = None
    is_active: Optional[bool] = None


class CategoryOut(CategoryBase):
    id: int
    slug: str
    product_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductVariantIn(BaseModel):
    id: Optional[int] = None
    weight_label: str = Field(min_length=1, max_length=50)
    weight_grams: int = Field(gt=0, le=50000)
    sku: Optional[str] = Field(default=None, max_length=80)
    price: Decimal = Field(ge=0)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, le=95)
    cost_price: Decimal = Field(default=Decimal("0"), ge=0)
    stock_quantity: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=10, ge=0)
    is_default: bool = False
    is_active: bool = True


class ProductVariantOut(BaseModel):
    id: int
    product_id: int
    weight_label: str
    weight_grams: int
    sku: str
    price: float
    discount_percent: float
    final_price: float
    cost_price: float
    stock_quantity: int
    low_stock_threshold: int
    is_low_stock: bool
    in_stock: bool
    is_default: bool
    is_active: bool

    model_config = {"from_attributes": True}


class ProductImageIn(BaseModel):
    image_url: str = Field(min_length=1, max_length=600)
    public_id: Optional[str] = None
    alt_text: Optional[str] = None
    is_primary: bool = False
    sort_order: int = 0


class ProductImageOut(BaseModel):
    id: int
    product_id: int
    image_url: str
    public_id: Optional[str] = None
    alt_text: Optional[str] = None
    is_primary: bool
    sort_order: int

    model_config = {"from_attributes": True}


class NutritionalItem(BaseModel):
    label: str
    value: str


class ProductCreate(BaseModel):
    category_id: int
    name: str = Field(min_length=2, max_length=200)
    slug: Optional[str] = None
    short_tagline: Optional[str] = None
    description: str = ""
    health_benefits: List[str] = Field(default_factory=list)
    nutritional_highlights: List[Dict[str, Any]] = Field(default_factory=list)
    serving_size: Optional[str] = "30g (approx. 1 handful)"
    suggested_uses: List[str] = Field(default_factory=list)
    ingredients: str = ""
    storage_instructions: str = ""
    origin: Optional[str] = None
    badge: Optional[str] = None
    is_featured: bool = False
    is_best_seller: bool = False
    is_new_arrival: bool = False
    is_gift_box: bool = False
    is_price_on_request: bool = False
    is_active: bool = True
    display_order: int = 0
    variants: List[ProductVariantIn] = Field(min_length=1)
    images: List[ProductImageIn] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    category_id: Optional[int] = None
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    slug: Optional[str] = None
    short_tagline: Optional[str] = None
    description: Optional[str] = None
    health_benefits: Optional[List[str]] = None
    nutritional_highlights: Optional[List[Dict[str, Any]]] = None
    serving_size: Optional[str] = None
    suggested_uses: Optional[List[str]] = None
    ingredients: Optional[str] = None
    storage_instructions: Optional[str] = None
    origin: Optional[str] = None
    badge: Optional[str] = None
    is_featured: Optional[bool] = None
    is_best_seller: Optional[bool] = None
    is_new_arrival: Optional[bool] = None
    is_gift_box: Optional[bool] = None
    is_price_on_request: Optional[bool] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None
    variants: Optional[List[ProductVariantIn]] = None
    images: Optional[List[ProductImageIn]] = None


class ProductOut(BaseModel):
    id: int
    category_id: int
    category_name: str
    category_slug: str
    name: str
    slug: str
    short_tagline: Optional[str] = None
    description: str
    health_benefits: List[str]
    nutritional_highlights: List[Dict[str, Any]]
    serving_size: Optional[str] = None
    suggested_uses: List[str]
    ingredients: str
    storage_instructions: str
    origin: Optional[str] = None
    badge: Optional[str] = None
    is_featured: bool
    is_best_seller: bool
    is_new_arrival: bool
    is_gift_box: bool
    is_price_on_request: bool = False
    is_active: bool
    display_order: int
    variants: List[ProductVariantOut]
    images: List[ProductImageOut]
    primary_image: Optional[str] = None
    min_price: float = 0.0
    max_discount: float = 0.0
    in_stock: bool = True
    review_count: int = 0
    avg_rating: float = 5.0
    created_at: datetime

    model_config = {"from_attributes": True}


class StockAdjustmentRequest(BaseModel):
    variant_id: int
    adjustment_type: str = Field(pattern="^(add|remove|set)$")
    quantity: int = Field(ge=0)
    reason: str = Field(min_length=2, max_length=300)


class StockMovementOut(BaseModel):
    id: int
    product_id: int
    product_name: Optional[str] = None
    variant_id: int
    weight_label: Optional[str] = None
    sku: Optional[str] = None
    order_id: Optional[int] = None
    movement_type: str
    quantity_change: int
    previous_quantity: int
    new_quantity: int
    reason: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
