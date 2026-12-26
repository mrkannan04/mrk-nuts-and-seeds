"""Server-side pricing, coupon validation, delivery fee, and tax calculation service."""
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.marketing import Coupon
from app.models.product import ProductVariant
from app.models.settings import BusinessSettings
from app.schemas.order import CartItemInput, CartQuoteLineItem, CartQuoteResponse

TWO_PLACES = Decimal("0.01")


def _q(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def get_or_create_settings(db: Session) -> BusinessSettings:
    biz = db.query(BusinessSettings).first()
    if not biz:
        biz = BusinessSettings()
        db.add(biz)
        db.commit()
        db.refresh(biz)
    return biz


def variant_final_price(variant: ProductVariant) -> Decimal:
    price = Decimal(str(variant.price))
    discount = Decimal(str(variant.discount_percent or 0))
    if discount > 0:
        discounted = price * (Decimal("100") - discount) / Decimal("100")
        return _q(discounted)
    return _q(price)


def validate_coupon(
    db: Session,
    coupon_code: Optional[str],
    subtotal: Decimal,
) -> Tuple[Optional[Coupon], Decimal, Optional[str]]:
    if not coupon_code or not coupon_code.strip():
        return None, Decimal("0.00"), None

    code = coupon_code.strip().upper()
    coupon = db.query(Coupon).filter(Coupon.code == code).first()
    if not coupon or not coupon.is_active:
        return None, Decimal("0.00"), f"Coupon '{code}' is invalid or inactive."

    now = datetime.now(timezone.utc)
    if coupon.valid_from:
        vf = coupon.valid_from if coupon.valid_from.tzinfo else coupon.valid_from.replace(tzinfo=timezone.utc)
        if now < vf:
            return None, Decimal("0.00"), f"Coupon '{code}' is not active yet."
    if coupon.valid_until:
        vu = coupon.valid_until if coupon.valid_until.tzinfo else coupon.valid_until.replace(tzinfo=timezone.utc)
        if now > vu:
            return None, Decimal("0.00"), f"Coupon '{code}' has expired."

    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        return None, Decimal("0.00"), f"Coupon '{code}' has reached its usage limit."

    min_order = Decimal(str(coupon.min_order_amount or 0))
    if subtotal < min_order:
        return (
            None,
            Decimal("0.00"),
            f"Minimum order of {min_order:.2f} required to use '{code}'.",
        )

    value = Decimal(str(coupon.discount_value))
    if coupon.discount_type == "percentage":
        discount = _q(subtotal * value / Decimal("100"))
        if coupon.max_discount_amount is not None:
            max_cap = Decimal(str(coupon.max_discount_amount))
            if discount > max_cap:
                discount = _q(max_cap)
    else:
        discount = _q(min(value, subtotal))

    return coupon, discount, f"Coupon '{code}' applied!"


def calculate_cart_quote(
    db: Session,
    items: List[CartItemInput],
    coupon_code: Optional[str] = None,
) -> Tuple[CartQuoteResponse, Optional[Coupon]]:
    biz = get_or_create_settings(db)
    quote_lines: List[CartQuoteLineItem] = []
    subtotal = Decimal("0.00")
    all_in_stock = True

    for item in items:
        if item.is_custom_mix:
            if not item.custom_mix_items or not item.custom_mix_weight_grams:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Custom dry-fruit mix requires ingredients and total pack weight.",
                )
            total_pct = sum(sel.percentage for sel in item.custom_mix_items)
            if total_pct != 100:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Custom mix ingredient percentages must add up to 100%.",
                )

            mix_unit_price = Decimal("0.00")
            mix_components = []
            mix_in_stock = True
            min_available = 999999

            for sel in item.custom_mix_items:
                variant = db.query(ProductVariant).filter(ProductVariant.id == sel.variant_id).first()
                if not variant or not variant.is_active or not variant.product.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Ingredient variant {sel.variant_id} is unavailable.",
                    )
                per_gram = variant_final_price(variant) / Decimal(str(variant.weight_grams))
                grams_used = Decimal(str(item.custom_mix_weight_grams)) * Decimal(str(sel.percentage)) / Decimal("100")
                component_price = _q(per_gram * grams_used)
                mix_unit_price += component_price

                if variant.stock_quantity < item.quantity:
                    mix_in_stock = False
                    all_in_stock = False
                min_available = min(min_available, variant.stock_quantity)
                mix_components.append(
                    {
                        "product_id": variant.product_id,
                        "variant_id": variant.id,
                        "product_name": variant.product.name,
                        "percentage": sel.percentage,
                        "grams": float(grams_used),
                    }
                )

            # Premium airtight glass/tin jar packaging fee for custom mix
            mix_unit_price = _q(mix_unit_price + Decimal("40.00"))
            line_total = _q(mix_unit_price * Decimal(str(item.quantity)))
            subtotal += line_total

            quote_lines.append(
                CartQuoteLineItem(
                    product_id=None,
                    variant_id=None,
                    product_name=item.custom_mix_name or "Custom Signature Dry-Fruit Mix",
                    weight_label=f"{item.custom_mix_weight_grams}g Custom Jar",
                    quantity=item.quantity,
                    unit_price=float(mix_unit_price),
                    discount_percent=0.0,
                    line_total=float(line_total),
                    available_stock=min_available if min_available != 999999 else 0,
                    in_stock=mix_in_stock,
                    is_custom_mix=True,
                    custom_mix_details={"components": mix_components, "weight_grams": item.custom_mix_weight_grams},
                )
            )
            continue

        if not item.variant_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Each cart item must specify a valid variant_id.",
            )

        variant = db.query(ProductVariant).filter(ProductVariant.id == item.variant_id).first()
        if not variant or not variant.is_active or not variant.product.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product variant {item.variant_id} is unavailable.",
            )
        if getattr(variant.product, "is_price_on_request", False):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{variant.product.name} is priced on seasonal request. Please enquire via WhatsApp.",
            )

        unit_price = variant_final_price(variant)
        line_total = _q(unit_price * Decimal(str(item.quantity)))
        subtotal += line_total

        in_stock = variant.stock_quantity >= item.quantity
        if not in_stock:
            all_in_stock = False

        quote_lines.append(
            CartQuoteLineItem(
                product_id=variant.product_id,
                variant_id=variant.id,
                product_name=variant.product.name,
                weight_label=variant.weight_label,
                quantity=item.quantity,
                unit_price=float(unit_price),
                discount_percent=float(variant.discount_percent or 0),
                line_total=float(line_total),
                available_stock=variant.stock_quantity,
                in_stock=in_stock,
                is_custom_mix=False,
                custom_mix_details=None,
            )
        )

    coupon, discount_amount, coupon_message = validate_coupon(db, coupon_code, subtotal)
    taxable_amount = max(Decimal("0.00"), subtotal - discount_amount)

    threshold = Decimal(str(biz.free_delivery_threshold or 0))
    base_delivery = Decimal(str(biz.delivery_charge or 0))
    delivery_charge = Decimal("0.00") if taxable_amount >= threshold or taxable_amount == 0 else _q(base_delivery)

    tax_rate = Decimal(str(biz.tax_rate or 0))
    tax_amount = _q(taxable_amount * tax_rate / Decimal("100"))
    grand_total = _q(taxable_amount + delivery_charge + tax_amount)

    response = CartQuoteResponse(
        items=quote_lines,
        subtotal=float(subtotal),
        discount_amount=float(discount_amount),
        coupon_code=coupon.code if coupon else None,
        coupon_message=coupon_message,
        delivery_charge=float(delivery_charge),
        free_delivery_threshold=float(threshold),
        tax_rate=float(tax_rate),
        tax_label=biz.tax_label,
        tax_amount=float(tax_amount),
        grand_total=float(grand_total),
        currency_symbol=biz.currency_symbol,
        all_in_stock=all_in_stock,
    )
    return response, coupon
