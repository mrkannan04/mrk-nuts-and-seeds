"""Pydantic schemas for cart calculation, WhatsApp checkout, orders, customers, and invoices."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CustomMixSelection(BaseModel):
    variant_id: int
    percentage: int = Field(ge=5, le=100)


class CartItemInput(BaseModel):
    variant_id: Optional[int] = None
    quantity: int = Field(ge=1, le=500)
    is_custom_mix: bool = False
    custom_mix_weight_grams: Optional[int] = Field(default=None, ge=100, le=5000)
    custom_mix_items: Optional[List[CustomMixSelection]] = None
    custom_mix_name: Optional[str] = None


class CartQuoteRequest(BaseModel):
    items: List[CartItemInput] = Field(min_length=1)
    coupon_code: Optional[str] = None


class CartQuoteLineItem(BaseModel):
    product_id: Optional[int] = None
    variant_id: Optional[int] = None
    product_name: str
    weight_label: str
    quantity: int
    unit_price: float
    discount_percent: float
    line_total: float
    available_stock: int
    in_stock: bool
    is_custom_mix: bool = False
    custom_mix_details: Optional[Dict[str, Any]] = None


class CartQuoteResponse(BaseModel):
    items: List[CartQuoteLineItem]
    subtotal: float
    discount_amount: float
    coupon_code: Optional[str] = None
    coupon_message: Optional[str] = None
    delivery_charge: float
    free_delivery_threshold: float
    tax_rate: float
    tax_label: str
    tax_amount: float
    grand_total: float
    currency_symbol: str
    all_in_stock: bool


class WhatsAppCheckoutRequest(BaseModel):
    customer_name: str = Field(min_length=2, max_length=180)
    mobile: str = Field(min_length=7, max_length=25)
    delivery_address: str = Field(min_length=5, max_length=1000)
    notes: Optional[str] = Field(default=None, max_length=1000)
    coupon_code: Optional[str] = None
    items: List[CartItemInput] = Field(min_length=1)


class OrderItemOut(BaseModel):
    id: int
    product_id: Optional[int] = None
    variant_id: Optional[int] = None
    product_name: str
    weight_label: str
    quantity: int
    unit_price: float
    unit_cost: float
    discount_percent: float
    line_total: float
    is_custom_mix: bool
    custom_mix_details: Optional[Dict[str, Any]] = None

    model_config = {"from_attributes": True}


class OrderStatusHistoryOut(BaseModel):
    id: int
    previous_status: Optional[str] = None
    new_status: str
    note: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: int
    order_number: str
    customer_id: int
    customer_name: str
    customer_mobile: str
    delivery_address: str
    notes: Optional[str] = None
    status: str
    payment_status: str
    payment_method: str
    coupon_code: Optional[str] = None
    subtotal: float
    discount_amount: float
    delivery_charge: float
    tax_amount: float
    grand_total: float
    stock_deducted: bool
    whatsapp_message: Optional[str] = None
    confirmed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemOut] = Field(default_factory=list)
    status_history: List[OrderStatusHistoryOut] = Field(default_factory=list)
    invoice_number: Optional[str] = None

    model_config = {"from_attributes": True}


class WhatsAppCheckoutResponse(BaseModel):
    order: OrderOut
    whatsapp_url: str
    whatsapp_message: str


class OrderStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(Pending|Confirmed|Processing|Ready|Shipped|Delivered|Cancelled)$")
    note: Optional[str] = Field(default=None, max_length=500)


class OrderPaymentUpdateRequest(BaseModel):
    payment_status: str = Field(pattern="^(Unpaid|Paid|Partial|Refunded)$")


class CustomerSummaryOut(BaseModel):
    id: int
    name: str
    mobile: str
    email: Optional[str] = None
    default_address: Optional[str] = None
    total_orders: int
    total_spent: float
    last_order_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InvoiceOut(BaseModel):
    id: int
    invoice_number: str
    order_id: int
    order_number: Optional[str] = None
    invoice_date: datetime
    customer_name: str
    customer_mobile: str
    delivery_address: str
    subtotal: float
    discount_amount: float
    delivery_charge: float
    tax_rate: float
    tax_amount: float
    grand_total: float
    payment_status: str
    pdf_filename: Optional[str] = None
    regenerated_count: int
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
