"""Admin marketing, reviews moderation, contact inbox, and expenses routes."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.marketing import Banner, ContactMessage, Coupon, Expense, ProductReview, Testimonial
from app.models.user import AdminUser
from app.schemas.marketing import (
    BannerIn,
    BannerOut,
    ContactMessageOut,
    CouponIn,
    CouponOut,
    ExpenseIn,
    ExpenseOut,
    ProductReviewOut,
    TestimonialIn,
    TestimonialOut,
)
from app.services.auth_service import get_current_admin, require_roles

router = APIRouter(prefix="/admin/marketing", tags=["Admin Marketing & Expenses"])


# --- Banners ---
@router.get("/banners", response_model=List[BannerOut])
def list_banners(_: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    return db.query(Banner).order_by(Banner.sort_order.asc(), Banner.id.asc()).all()


@router.post("/banners", response_model=BannerOut, status_code=status.HTTP_201_CREATED)
def create_banner(
    payload: BannerIn,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    banner = Banner(**payload.model_dump())
    db.add(banner)
    db.commit()
    db.refresh(banner)
    return banner


@router.put("/banners/{banner_id}", response_model=BannerOut)
def update_banner(
    banner_id: int,
    payload: BannerIn,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    banner = db.query(Banner).filter(Banner.id == banner_id).first()
    if not banner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Banner not found.")
    for k, v in payload.model_dump().items():
        setattr(banner, k, v)
    db.commit()
    db.refresh(banner)
    return banner


@router.delete("/banners/{banner_id}")
def delete_banner(
    banner_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    banner = db.query(Banner).filter(Banner.id == banner_id).first()
    if not banner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Banner not found.")
    db.delete(banner)
    db.commit()
    return {"message": "Banner deleted."}


# --- Coupons ---
@router.get("/coupons", response_model=List[CouponOut])
def list_coupons(_: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    return db.query(Coupon).order_by(Coupon.id.desc()).all()


@router.post("/coupons", response_model=CouponOut, status_code=status.HTTP_201_CREATED)
def create_coupon(
    payload: CouponIn,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(Coupon).filter(Coupon.code == code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Coupon code already exists.")
    data = payload.model_dump()
    data["code"] = code
    coupon = Coupon(**data)
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return coupon


@router.put("/coupons/{coupon_id}", response_model=CouponOut)
def update_coupon(
    coupon_id: int,
    payload: CouponIn,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not coupon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found.")
    data = payload.model_dump()
    data["code"] = data["code"].strip().upper()
    for k, v in data.items():
        setattr(coupon, k, v)
    db.commit()
    db.refresh(coupon)
    return coupon


@router.delete("/coupons/{coupon_id}")
def delete_coupon(
    coupon_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    coupon = db.query(Coupon).filter(Coupon.id == coupon_id).first()
    if not coupon:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coupon not found.")
    db.delete(coupon)
    db.commit()
    return {"message": "Coupon deleted."}


# --- Testimonials ---
@router.get("/testimonials", response_model=List[TestimonialOut])
def list_testimonials(_: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    return db.query(Testimonial).order_by(Testimonial.id.desc()).all()


@router.post("/testimonials", response_model=TestimonialOut, status_code=status.HTTP_201_CREATED)
def create_testimonial(
    payload: TestimonialIn,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    t = Testimonial(**payload.model_dump())
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.put("/testimonials/{testimonial_id}", response_model=TestimonialOut)
def update_testimonial(
    testimonial_id: int,
    payload: TestimonialIn,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    t = db.query(Testimonial).filter(Testimonial.id == testimonial_id).first()
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Testimonial not found.")
    for k, v in payload.model_dump().items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return t


@router.delete("/testimonials/{testimonial_id}")
def delete_testimonial(
    testimonial_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    t = db.query(Testimonial).filter(Testimonial.id == testimonial_id).first()
    if not t:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Testimonial not found.")
    db.delete(t)
    db.commit()
    return {"message": "Testimonial deleted."}


# --- Reviews Moderation ---
@router.get("/reviews", response_model=List[ProductReviewOut])
def list_reviews(_: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    reviews = (
        db.query(ProductReview)
        .options(joinedload(ProductReview.product))
        .order_by(ProductReview.created_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "product_name": r.product.name if r.product else None,
            "customer_name": r.customer_name,
            "rating": r.rating,
            "title": r.title,
            "comment": r.comment,
            "is_verified_purchase": r.is_verified_purchase,
            "is_approved": r.is_approved,
            "created_at": r.created_at,
        }
        for r in reviews
    ]


@router.patch("/reviews/{review_id}/toggle")
def toggle_review_approval(
    review_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    r = db.query(ProductReview).filter(ProductReview.id == review_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    r.is_approved = not r.is_approved
    db.commit()
    return {"id": r.id, "is_approved": r.is_approved}


# --- Expenses (for Profit Estimates) ---
@router.get("/expenses", response_model=List[ExpenseOut])
def list_expenses(_: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    return db.query(Expense).order_by(Expense.expense_date.desc(), Expense.id.desc()).all()


@router.post("/expenses", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseIn,
    admin: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    exp = Expense(**payload.model_dump(), created_by_admin_id=admin.id)
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp


@router.delete("/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    exp = db.query(Expense).filter(Expense.id == expense_id).first()
    if not exp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found.")
    db.delete(exp)
    db.commit()
    return {"message": "Expense deleted."}


# --- Contact Messages ---
@router.get("/contact-messages", response_model=List[ContactMessageOut])
def list_contact_messages(_: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)):
    return db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).all()


@router.patch("/contact-messages/{msg_id}/resolve")
def resolve_contact_message(
    msg_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager", "staff"])),
    db: Session = Depends(get_db),
):
    msg = db.query(ContactMessage).filter(ContactMessage.id == msg_id).first()
    if not msg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.")
    msg.is_resolved = not msg.is_resolved
    db.commit()
    return {"id": msg.id, "is_resolved": msg.is_resolved}
