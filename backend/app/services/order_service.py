"""Order creation, WhatsApp message formatting, and status transition workflow."""
from datetime import datetime, timezone
from decimal import Decimal
import re
from typing import Optional
from urllib.parse import quote
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.order import Customer, Order, OrderItem, OrderStatusHistory, ORDER_STATUSES
from app.models.product import ProductVariant
from app.services.inventory_service import deduct_order_stock, restore_order_stock
from app.services.pricing_service import calculate_cart_quote, get_or_create_settings
from app.schemas.order import WhatsAppCheckoutRequest


def normalize_mobile(mobile: str) -> str:
    digits = re.sub(r"[^\d+]", "", mobile.strip())
    return digits


def _generate_order_number(db: Session) -> str:
    today_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    prefix = f"MRK-{today_str}-"
    count_today = db.query(Order).filter(Order.order_number.like(f"{prefix}%")).count()
    seq = count_today + 1
    candidate = f"{prefix}{seq:04d}"
    while db.query(Order).filter(Order.order_number == candidate).first():
        seq += 1
        candidate = f"{prefix}{seq:04d}"
    return candidate


def format_whatsapp_order_message(order: Order, biz) -> str:
    sym = biz.currency_symbol or "₹"
    lines = [
        f"*{biz.brand_name}*",
        f"_{biz.tagline}_",
        "--------------------------------",
        f"*NEW ORDER: {order.order_number}*",
        f"Date: {order.created_at.strftime('%d %b %Y, %I:%M %p')}",
        "",
        "*Customer Details:*",
        f"Name: {order.customer_name}",
        f"Mobile: {order.customer_mobile}",
        f"Delivery Address: {order.delivery_address}",
    ]
    if order.notes:
        lines.append(f"Notes: {order.notes}")

    lines.extend(["", "*Order Items:*"])
    for idx, item in enumerate(order.items, start=1):
        lines.append(
            f"{idx}. {item.product_name} ({item.weight_label}) x {item.quantity} "
            f"@ {sym}{float(item.unit_price):,.2f} = {sym}{float(item.line_total):,.2f}"
        )

    lines.extend(
        [
            "--------------------------------",
            f"Subtotal: {sym}{float(order.subtotal):,.2f}",
        ]
    )
    if float(order.discount_amount) > 0:
        coupon_tag = f" ({order.coupon_code})" if order.coupon_code else ""
        lines.append(f"Discount{coupon_tag}: -{sym}{float(order.discount_amount):,.2f}")
    lines.append(
        f"Delivery Fee: {'FREE' if float(order.delivery_charge) == 0 else f'{sym}{float(order.delivery_charge):,.2f}'}"
    )
    if float(order.tax_amount) > 0:
        lines.append(f"{biz.tax_label} ({float(biz.tax_rate):g}%): {sym}{float(order.tax_amount):,.2f}")
    lines.extend(
        [
            f"*Grand Total: {sym}{float(order.grand_total):,.2f}*",
            "--------------------------------",
            "Please confirm my order. Thank you!",
        ]
    )
    return "\n".join(lines)


def build_whatsapp_url(whatsapp_number: str, message: str) -> str:
    clean_num = re.sub(r"\D", "", whatsapp_number or "")
    return f"https://wa.me/{clean_num}?text={quote(message)}"


def create_whatsapp_order(db: Session, payload: WhatsAppCheckoutRequest) -> tuple[Order, str, str]:
    biz = get_or_create_settings(db)
    quote_res, coupon = calculate_cart_quote(db, payload.items, payload.coupon_code)

    if not quote_res.all_in_stock:
        out_items = [i.product_name for i in quote_res.items if not i.in_stock]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock for: {', '.join(out_items)}. Please adjust quantities.",
        )

    if payload.coupon_code and payload.coupon_code.strip() and not coupon:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=quote_res.coupon_message or "Invalid coupon code.",
        )

    clean_mobile = normalize_mobile(payload.mobile)
    customer = db.query(Customer).filter(Customer.mobile == clean_mobile).first()
    if not customer:
        customer = Customer(
            name=payload.customer_name.strip(),
            mobile=clean_mobile,
            default_address=payload.delivery_address.strip(),
        )
        db.add(customer)
        db.flush()
    else:
        customer.name = payload.customer_name.strip()
        customer.default_address = payload.delivery_address.strip()

    order = Order(
        order_number=_generate_order_number(db),
        customer_id=customer.id,
        customer_name=payload.customer_name.strip(),
        customer_mobile=clean_mobile,
        delivery_address=payload.delivery_address.strip(),
        notes=payload.notes.strip() if payload.notes else None,
        status="Pending",
        payment_status="Unpaid",
        payment_method="WhatsApp Order",
        coupon_code=coupon.code if coupon else None,
        subtotal=Decimal(str(quote_res.subtotal)),
        discount_amount=Decimal(str(quote_res.discount_amount)),
        delivery_charge=Decimal(str(quote_res.delivery_charge)),
        tax_amount=Decimal(str(quote_res.tax_amount)),
        grand_total=Decimal(str(quote_res.grand_total)),
        stock_deducted=False,
    )
    db.add(order)
    db.flush()

    for line in quote_res.items:
        unit_cost = Decimal("0.00")
        if line.variant_id:
            variant = db.query(ProductVariant).filter(ProductVariant.id == line.variant_id).first()
            if variant:
                unit_cost = Decimal(str(variant.cost_price or 0))
        elif line.is_custom_mix and line.custom_mix_details:
            for comp in line.custom_mix_details.get("components", []):
                v = db.query(ProductVariant).filter(ProductVariant.id == comp["variant_id"]).first()
                if v:
                    per_gram_cost = Decimal(str(v.cost_price or 0)) / Decimal(str(v.weight_grams))
                    unit_cost += per_gram_cost * Decimal(str(comp["grams"]))

        order_item = OrderItem(
            order_id=order.id,
            product_id=line.product_id,
            variant_id=line.variant_id,
            product_name=line.product_name,
            weight_label=line.weight_label,
            quantity=line.quantity,
            unit_price=Decimal(str(line.unit_price)),
            unit_cost=unit_cost.quantize(Decimal("0.01")),
            discount_percent=Decimal(str(line.discount_percent)),
            line_total=Decimal(str(line.line_total)),
            is_custom_mix=line.is_custom_mix,
            custom_mix_details=line.custom_mix_details,
        )
        db.add(order_item)

    if coupon:
        coupon.used_count += 1

    db.add(
        OrderStatusHistory(
            order_id=order.id,
            previous_status=None,
            new_status="Pending",
            note="Order placed via WhatsApp storefront checkout.",
        )
    )
    db.flush()
    db.refresh(order)

    if biz.stock_policy == "deduct_on_create":
        deduct_order_stock(db, order)

    wa_msg = format_whatsapp_order_message(order, biz)
    order.whatsapp_message = wa_msg
    wa_url = build_whatsapp_url(biz.whatsapp_number, wa_msg)

    db.commit()
    db.refresh(order)
    return order, wa_url, wa_msg


def update_order_status(
    db: Session,
    order: Order,
    new_status: str,
    note: Optional[str] = None,
    admin_user_id: Optional[int] = None,
) -> Order:
    if new_status not in ORDER_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid order status.")

    prev_status = order.status
    if prev_status == new_status:
        return order

    if prev_status == "Cancelled" and new_status != "Cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cancelled orders cannot be reopened. Please create a new order.",
        )

    active_fulfilled_states = {"Confirmed", "Processing", "Ready", "Shipped", "Delivered"}
    if new_status in active_fulfilled_states and not order.stock_deducted:
        deduct_order_stock(db, order, admin_user_id=admin_user_id)
        if not order.confirmed_at:
            order.confirmed_at = datetime.now(timezone.utc)
    elif new_status == "Cancelled" and order.stock_deducted:
        restore_order_stock(db, order, admin_user_id=admin_user_id)

    order.status = new_status
    db.add(
        OrderStatusHistory(
            order_id=order.id,
            previous_status=prev_status,
            new_status=new_status,
            changed_by_admin_id=admin_user_id,
            note=note or f"Status updated from {prev_status} to {new_status}",
        )
    )
    db.commit()
    db.refresh(order)
    return order
