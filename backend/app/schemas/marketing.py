"""Pydantic schemas for banners, coupons, testimonials, reviews, expenses, and contact."""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class BannerIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    subtitle: Optional[str] = None
    cta_text: Optional[str] = "Shop Collection"
    cta_link: Optional[str] = "/shop"
    image_url: Optional[str] = None
    badge_text: Optional[str] = None
    position: str = Field(default="hero", pattern="^(hero|promo|offer_strip)$")
    is_active: bool = True
    sort_order: int = 0


class BannerOut(BannerIn):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CouponIn(BaseModel):
    code: str = Field(min_length=2, max_length=50)
    description: Optional[str] = None
    discount_type: str = Field(default="percentage", pattern="^(percentage|fixed)$")
    discount_value: Decimal = Field(gt=0)
    min_order_amount: Decimal = Field(default=Decimal("0"), ge=0)
    max_discount_amount: Optional[Decimal] = Field(default=None, ge=0)
    usage_limit: Optional[int] = Field(default=None, ge=1)
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: bool = True


class CouponOut(BaseModel):
    id: int
    code: str
    description: Optional[str] = None
    discount_type: str
    discount_value: float
    min_order_amount: float
    max_discount_amount: Optional[float] = None
    usage_limit: Optional[int] = None
    used_count: int
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TestimonialIn(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    location: Optional[str] = None
    rating: int = Field(default=5, ge=1, le=5)
    quote: str = Field(min_length=5, max_length=1000)
    product_bought: Optional[str] = None
    is_featured: bool = True
    is_active: bool = True


class TestimonialOut(TestimonialIn):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ProductReviewIn(BaseModel):
    customer_name: str = Field(min_length=2, max_length=120)
    rating: int = Field(default=5, ge=1, le=5)
    title: Optional[str] = Field(default=None, max_length=180)
    comment: str = Field(min_length=5, max_length=1500)


class ProductReviewOut(BaseModel):
    id: int
    product_id: int
    product_name: Optional[str] = None
    customer_name: str
    rating: int
    title: Optional[str] = None
    comment: str
    is_verified_purchase: bool
    is_approved: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ExpenseIn(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    category: str = Field(default="operations", max_length=60)
    amount: Decimal = Field(gt=0)
    expense_date: date
    notes: Optional[str] = None


class ExpenseOut(BaseModel):
    id: int
    title: str
    category: str
    amount: float
    expense_date: date
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ContactMessageIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    mobile: Optional[str] = Field(default=None, max_length=30)
    subject: Optional[str] = Field(default=None, max_length=200)
    message: str = Field(min_length=5, max_length=2000)


class ContactMessageOut(BaseModel):
    id: int
    name: str
    email: Optional[str] = None
    mobile: Optional[str] = None
    subject: Optional[str] = None
    message: str
    is_resolved: bool
    created_at: datetime

    model_config = {"from_attributes": True}
