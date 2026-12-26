"""Business settings model."""
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Integer, JSON, Numeric, String, Text
from app.database import Base


class BusinessSettings(Base):
    __tablename__ = "business_settings"

    id = Column(Integer, primary_key=True, index=True)
    brand_name = Column(String(180), nullable=False, default="Mr. K Nuts and Seeds")
    tagline = Column(String(250), nullable=False, default="Pure Goodness. Naturally Better.")
    logo_url = Column(String(600), nullable=True)
    announcement_text = Column(
        String(350),
        nullable=False,
        default="Free Delivery on orders above ₹1,499 • Use code PURE10 for 10% off your harvest box",
    )
    whatsapp_number = Column(String(30), nullable=False, default="919876543210")
    phone_number = Column(String(30), nullable=False, default="+91 98765 43210")
    email = Column(String(255), nullable=False, default="hello@misternutsandseeds.com")
    address = Column(
        Text,
        nullable=False,
        default="42 Botanical Market Road, Indiranagar, Bengaluru, Karnataka 560038",
    )
    delivery_charge = Column(Numeric(10, 2), nullable=False, default=75)
    free_delivery_threshold = Column(Numeric(10, 2), nullable=False, default=1499)
    tax_rate = Column(Numeric(5, 2), nullable=False, default=5)
    tax_label = Column(String(40), nullable=False, default="GST")
    gst_number = Column(String(60), nullable=True, default="29AABCM1234F1Z5")
    invoice_prefix = Column(String(20), nullable=False, default="INV-MRK")
    invoice_footer_note = Column(
        Text,
        nullable=False,
        default="Thank you for choosing Mr. K Nuts and Seeds — Pure Goodness. Naturally Better.",
    )
    currency_code = Column(String(10), nullable=False, default="INR")
    currency_symbol = Column(String(10), nullable=False, default="₹")
    stock_policy = Column(
        String(30),
        nullable=False,
        default="deduct_on_confirm",
    )  # deduct_on_confirm | deduct_on_create
    social_links = Column(
        JSON,
        nullable=False,
        default=lambda: {
            "instagram": "https://instagram.com/misternutsandseeds",
            "facebook": "https://facebook.com/misternutsandseeds",
            "youtube": "",
        },
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
