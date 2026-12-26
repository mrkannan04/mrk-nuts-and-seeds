"""Public customer storefront API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.category import Category
from app.models.marketing import Banner, ContactMessage, Coupon, ProductReview, Testimonial
from app.models.product import Product
from app.schemas.marketing import ContactMessageIn, ProductReviewIn, ProductReviewOut
from app.schemas.order import (
    CartQuoteRequest,
    CartQuoteResponse,
    WhatsAppCheckoutRequest,
    WhatsAppCheckoutResponse,
)
from app.services.order_service import create_whatsapp_order
from app.services.pricing_service import calculate_cart_quote, get_or_create_settings
from app.services.serializers import serialize_category, serialize_order, serialize_product

router = APIRouter(prefix="/public", tags=["Customer Storefront"])


@router.get("/storefront")
def get_storefront_bootstrap(db: Session = Depends(get_db)):
    biz = get_or_create_settings(db)
    categories = (
        db.query(Category)
        .filter(Category.is_active == True)
        .order_by(Category.display_order.asc(), Category.name.asc())
        .all()
    )
    banners = (
        db.query(Banner)
        .filter(Banner.is_active == True)
        .order_by(Banner.sort_order.asc(), Banner.id.asc())
        .all()
    )
    testimonials = (
        db.query(Testimonial)
        .filter(Testimonial.is_active == True)
        .order_by(Testimonial.is_featured.desc(), Testimonial.id.desc())
        .all()
    )
    active_coupons = (
        db.query(Coupon)
        .filter(Coupon.is_active == True)
        .order_by(Coupon.id.asc())
        .all()
    )
    return {
        "settings": {
            "brand_name": biz.brand_name,
            "tagline": biz.tagline,
            "logo_url": biz.logo_url,
            "announcement_text": biz.announcement_text,
            "whatsapp_number": biz.whatsapp_number,
            "phone_number": biz.phone_number,
            "email": biz.email,
            "address": biz.address,
            "delivery_charge": float(biz.delivery_charge),
            "free_delivery_threshold": float(biz.free_delivery_threshold),
            "tax_rate": float(biz.tax_rate),
            "tax_label": biz.tax_label,
            "currency_code": biz.currency_code,
            "currency_symbol": biz.currency_symbol,
            "social_links": biz.social_links or {},
        },
        "categories": [serialize_category(c) for c in categories],
        "banners": [
            {
                "id": b.id,
                "title": b.title,
                "subtitle": b.subtitle,
                "cta_text": b.cta_text,
                "cta_link": b.cta_link,
                "image_url": b.image_url,
                "badge_text": b.badge_text,
                "position": b.position,
            }
            for b in banners
        ],
        "testimonials": [
            {
                "id": t.id,
                "customer_name": t.customer_name,
                "location": t.location,
                "rating": t.rating,
                "quote": t.quote,
                "product_bought": t.product_bought,
                "is_featured": t.is_featured,
            }
            for t in testimonials
        ],
        "offers": [
            {
                "code": c.code,
                "description": c.description,
                "discount_type": c.discount_type,
                "discount_value": float(c.discount_value),
                "min_order_amount": float(c.min_order_amount or 0),
            }
            for c in active_coupons
        ],
    }


@router.get("/products")
def list_public_products(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    featured: Optional[bool] = Query(default=None),
    best_seller: Optional[bool] = Query(default=None),
    new_arrival: Optional[bool] = Query(default=None),
    gift_box: Optional[bool] = Query(default=None),
    in_stock: Optional[bool] = Query(default=None),
    sort: str = Query(default="featured"),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Product)
        .options(
            joinedload(Product.category),
            joinedload(Product.variants),
            joinedload(Product.images),
            joinedload(Product.reviews),
        )
        .filter(Product.is_active == True)
    )

    if category and category != "all":
        query = query.join(Category).filter(Category.slug == category)
    if featured is True:
        query = query.filter(Product.is_featured == True)
    if best_seller is True:
        query = query.filter(Product.is_best_seller == True)
    if new_arrival is True:
        query = query.filter(Product.is_new_arrival == True)
    if gift_box is True:
        query = query.filter(Product.is_gift_box == True)

    products = query.order_by(Product.display_order.asc(), Product.id.asc()).all()
    serialized = [serialize_product(p) for p in products if p.category and p.category.is_active]

    if search:
        term = search.strip().lower()
        serialized = [
            p
            for p in serialized
            if term in p["name"].lower()
            or term in (p["short_tagline"] or "").lower()
            or term in (p["description"] or "").lower()
            or term in p["category_name"].lower()
            or any(term in b.lower() for b in p["health_benefits"])
        ]

    if min_price is not None:
        serialized = [p for p in serialized if p["min_price"] >= min_price]
    if max_price is not None:
        serialized = [p for p in serialized if p["min_price"] <= max_price]
    if in_stock is True:
        serialized = [p for p in serialized if p["in_stock"]]

    if sort == "price_asc":
        serialized.sort(key=lambda x: x["min_price"])
    elif sort == "price_desc":
        serialized.sort(key=lambda x: x["min_price"], reverse=True)
    elif sort == "newest":
        serialized.sort(key=lambda x: x["created_at"], reverse=True)
    elif sort == "best_seller":
        serialized.sort(key=lambda x: (x["is_best_seller"], x["review_count"]), reverse=True)
    elif sort == "discount":
        serialized.sort(key=lambda x: x["max_discount"], reverse=True)
    else:
        serialized.sort(key=lambda x: (x.get("category_order", 999), x["display_order"], x["id"]))

    return serialized


@router.get("/products/{slug}")
def get_public_product(slug: str, db: Session = Depends(get_db)):
    product = (
        db.query(Product)
        .options(
            joinedload(Product.category),
            joinedload(Product.variants),
            joinedload(Product.images),
            joinedload(Product.reviews),
        )
        .filter(Product.slug == slug, Product.is_active == True)
        .first()
    )
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    data = serialize_product(product)
    approved_reviews = [
        {
            "id": r.id,
            "product_id": r.product_id,
            "customer_name": r.customer_name,
            "rating": r.rating,
            "title": r.title,
            "comment": r.comment,
            "is_verified_purchase": r.is_verified_purchase,
            "is_approved": r.is_approved,
            "created_at": r.created_at,
        }
        for r in sorted(product.reviews, key=lambda x: x.created_at, reverse=True)
        if r.is_approved
    ]
    data["reviews"] = approved_reviews
    return data


@router.post("/products/{slug}/reviews", response_model=ProductReviewOut, status_code=status.HTTP_201_CREATED)
def submit_product_review(slug: str, payload: ProductReviewIn, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.slug == slug, Product.is_active == True).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    review = ProductReview(
        product_id=product.id,
        customer_name=payload.customer_name.strip(),
        rating=payload.rating,
        title=payload.title.strip() if payload.title else None,
        comment=payload.comment.strip(),
        is_verified_purchase=False,
        is_approved=True,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return {
        "id": review.id,
        "product_id": review.product_id,
        "product_name": product.name,
        "customer_name": review.customer_name,
        "rating": review.rating,
        "title": review.title,
        "comment": review.comment,
        "is_verified_purchase": review.is_verified_purchase,
        "is_approved": review.is_approved,
        "created_at": review.created_at,
    }


@router.post("/cart/quote", response_model=CartQuoteResponse)
def quote_cart(payload: CartQuoteRequest, db: Session = Depends(get_db)):
    quote_res, _ = calculate_cart_quote(db, payload.items, payload.coupon_code)
    return quote_res


@router.post("/checkout/whatsapp", response_model=WhatsAppCheckoutResponse, status_code=status.HTTP_201_CREATED)
def checkout_whatsapp(payload: WhatsAppCheckoutRequest, db: Session = Depends(get_db)):
    order, wa_url, wa_msg = create_whatsapp_order(db, payload)
    return {
        "order": serialize_order(order),
        "whatsapp_url": wa_url,
        "whatsapp_message": wa_msg,
    }


@router.post("/contact", status_code=status.HTTP_201_CREATED)
def submit_contact_message(payload: ContactMessageIn, db: Session = Depends(get_db)):
    msg = ContactMessage(
        name=payload.name.strip(),
        email=payload.email,
        mobile=payload.mobile,
        subject=payload.subject,
        message=payload.message.strip(),
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return {"message": "Thank you for reaching out! Our team will respond shortly.", "id": msg.id}
