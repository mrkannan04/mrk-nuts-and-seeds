"""Helper serializers for converting SQLAlchemy ORM models into clean API dictionaries."""
from app.models.category import Category
from app.models.order import Order
from app.models.product import Product
from app.services.pricing_service import variant_final_price


def serialize_category(cat: Category) -> dict:
    active_count = sum(1 for p in cat.products if p.is_active)
    return {
        "id": cat.id,
        "name": cat.name,
        "slug": cat.slug,
        "description": cat.description,
        "image_url": cat.image_url,
        "display_order": cat.display_order,
        "is_active": cat.is_active,
        "product_count": active_count,
        "created_at": cat.created_at,
    }


def serialize_product(product: Product, include_inactive_variants: bool = False) -> dict:
    variants_list = []
    for v in product.variants:
        if not include_inactive_variants and not v.is_active:
            continue
        final_p = float(variant_final_price(v))
        variants_list.append(
            {
                "id": v.id,
                "product_id": v.product_id,
                "weight_label": v.weight_label,
                "weight_grams": v.weight_grams,
                "sku": v.sku,
                "price": float(v.price),
                "discount_percent": float(v.discount_percent or 0),
                "final_price": final_p,
                "cost_price": float(v.cost_price or 0),
                "stock_quantity": v.stock_quantity,
                "low_stock_threshold": v.low_stock_threshold,
                "is_low_stock": v.stock_quantity <= v.low_stock_threshold,
                "in_stock": v.stock_quantity > 0,
                "is_default": v.is_default,
                "is_active": v.is_active,
            }
        )

    images_list = [
        {
            "id": img.id,
            "product_id": img.product_id,
            "image_url": img.image_url,
            "public_id": img.public_id,
            "alt_text": img.alt_text,
            "is_primary": img.is_primary,
            "sort_order": img.sort_order,
        }
        for img in product.images
    ]
    primary_img = next((i["image_url"] for i in images_list if i["is_primary"]), None)
    if not primary_img and images_list:
        primary_img = images_list[0]["image_url"]

    approved_reviews = [r for r in product.reviews if r.is_approved]
    avg_rating = (
        round(sum(r.rating for r in approved_reviews) / len(approved_reviews), 1)
        if approved_reviews
        else 5.0
    )

    prices = [v["final_price"] for v in variants_list]
    discounts = [v["discount_percent"] for v in variants_list]

    return {
        "id": product.id,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else "",
        "category_slug": product.category.slug if product.category else "",
        "category_order": product.category.display_order if product.category else 999,
        "name": product.name,
        "slug": product.slug,
        "short_tagline": product.short_tagline,
        "description": product.description,
        "health_benefits": product.health_benefits or [],
        "nutritional_highlights": product.nutritional_highlights or [],
        "serving_size": product.serving_size,
        "suggested_uses": product.suggested_uses or [],
        "ingredients": product.ingredients or "",
        "storage_instructions": product.storage_instructions or "",
        "origin": product.origin,
        "badge": product.badge,
        "is_featured": product.is_featured,
        "is_best_seller": product.is_best_seller,
        "is_new_arrival": product.is_new_arrival,
        "is_gift_box": product.is_gift_box,
        "is_price_on_request": bool(getattr(product, "is_price_on_request", False)),
        "is_active": product.is_active,
        "display_order": product.display_order,
        "variants": variants_list,
        "images": images_list,
        "primary_image": primary_img,
        "min_price": min(prices) if prices else 0.0,
        "max_discount": max(discounts) if discounts else 0.0,
        "in_stock": any(v["in_stock"] for v in variants_list),
        "review_count": len(approved_reviews),
        "avg_rating": avg_rating,
        "created_at": product.created_at,
    }


def serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "customer_id": order.customer_id,
        "customer_name": order.customer_name,
        "customer_mobile": order.customer_mobile,
        "delivery_address": order.delivery_address,
        "notes": order.notes,
        "status": order.status,
        "payment_status": order.payment_status,
        "payment_method": order.payment_method,
        "coupon_code": order.coupon_code,
        "subtotal": float(order.subtotal),
        "discount_amount": float(order.discount_amount),
        "delivery_charge": float(order.delivery_charge),
        "tax_amount": float(order.tax_amount),
        "grand_total": float(order.grand_total),
        "stock_deducted": order.stock_deducted,
        "whatsapp_message": order.whatsapp_message,
        "confirmed_at": order.confirmed_at,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": [
            {
                "id": it.id,
                "product_id": it.product_id,
                "variant_id": it.variant_id,
                "product_name": it.product_name,
                "weight_label": it.weight_label,
                "quantity": it.quantity,
                "unit_price": float(it.unit_price),
                "unit_cost": float(it.unit_cost or 0),
                "discount_percent": float(it.discount_percent or 0),
                "line_total": float(it.line_total),
                "is_custom_mix": it.is_custom_mix,
                "custom_mix_details": it.custom_mix_details,
            }
            for it in order.items
        ],
        "status_history": [
            {
                "id": h.id,
                "previous_status": h.previous_status,
                "new_status": h.new_status,
                "note": h.note,
                "created_at": h.created_at,
            }
            for h in order.status_history
        ],
        "invoice_number": order.invoice.invoice_number if order.invoice else None,
    }
