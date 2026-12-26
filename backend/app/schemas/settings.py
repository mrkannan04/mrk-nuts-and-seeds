"""Pydantic schemas for business settings."""
from datetime import datetime
from decimal import Decimal
from typing import Dict, Optional
from pydantic import BaseModel, Field


class BusinessSettingsUpdate(BaseModel):
    brand_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    tagline: Optional[str] = Field(default=None, max_length=250)
    logo_url: Optional[str] = Field(default=None, max_length=600)
    announcement_text: Optional[str] = Field(default=None, max_length=350)
    whatsapp_number: Optional[str] = Field(default=None, min_length=7, max_length=30)
    phone_number: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = Field(default=None, max_length=500)
    delivery_charge: Optional[Decimal] = Field(default=None, ge=0)
    free_delivery_threshold: Optional[Decimal] = Field(default=None, ge=0)
    tax_rate: Optional[Decimal] = Field(default=None, ge=0, le=50)
    tax_label: Optional[str] = Field(default=None, max_length=40)
    gst_number: Optional[str] = Field(default=None, max_length=60)
    invoice_prefix: Optional[str] = Field(default=None, max_length=20)
    invoice_footer_note: Optional[str] = Field(default=None, max_length=500)
    currency_code: Optional[str] = Field(default=None, max_length=10)
    currency_symbol: Optional[str] = Field(default=None, max_length=10)
    stock_policy: Optional[str] = Field(default=None, pattern="^(deduct_on_confirm|deduct_on_create)$")
    social_links: Optional[Dict[str, str]] = None


class BusinessSettingsOut(BaseModel):
    id: int
    brand_name: str
    tagline: str
    logo_url: Optional[str] = None
    announcement_text: str
    whatsapp_number: str
    phone_number: str
    email: str
    address: str
    delivery_charge: float
    free_delivery_threshold: float
    tax_rate: float
    tax_label: str
    gst_number: Optional[str] = None
    invoice_prefix: str
    invoice_footer_note: str
    currency_code: str
    currency_symbol: str
    stock_policy: str
    social_links: Dict[str, str]
    updated_at: datetime

    model_config = {"from_attributes": True}
