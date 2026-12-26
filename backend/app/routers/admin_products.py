"""Admin category, product, variant, and image upload management routes."""
import re
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.category import Category
from app.models.order import OrderItem
from app.models.product import Product, ProductImage, ProductVariant
from app.models.user import AdminUser
from app.schemas.product import (
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
    ProductCreate,
    ProductOut,
    ProductUpdate,
)
from app.services.auth_service import get_current_admin, require_roles
from app.services.inventory_service import record_stock_movement
from app.services.serializers import serialize_category, serialize_product
from app.services.storage_service import upload_image

router = APIRouter(prefix="/admin", tags=["Admin Products & Categories"])


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower().strip()).strip("-")
    return slug or uuid.uuid4().hex[:8]


def _unique_slug(db: Session, model, base_slug: str, exclude_id: Optional[int] = None) -> str:
    candidate = base_slug
    counter = 1
    while True:
        q = db.query(model).filter(model.slug == candidate)
        if exclude_id:
            q = q.filter(model.id != exclude_id)
        if not q.first():
            return candidate
        counter += 1
        candidate = f"{base_slug}-{counter}"


def _unique_sku(db: Session, base_sku: str, exclude_id: Optional[int] = None) -> str:
    candidate = base_sku.upper()
    counter = 1
    while True:
        q = db.query(ProductVariant).filter(ProductVariant.sku == candidate)
        if exclude_id:
            q = q.filter(ProductVariant.id != exclude_id)
        if not q.first():
            return candidate
        counter += 1
        candidate = f"{base_sku.upper()}-{counter}"


@router.post("/uploads/image")
def upload_media_image(
    file: UploadFile = File(...),
    subfolder: str = Form(default="products"),
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
):
    safe_sub = re.sub(r"[^a-zA-Z0-9_-]", "", subfolder) or "products"
    return upload_image(file, safe_sub)


# --- Categories ---
@router.get("/categories", response_model=List[CategoryOut])
def admin_list_categories(
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    cats = db.query(Category).order_by(Category.display_order.asc(), Category.name.asc()).all()
    return [serialize_category(c) for c in cats]


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def admin_create_category(
    payload: CategoryCreate,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    if db.query(Category).filter(Category.name.ilike(payload.name.strip())).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category name already exists.")
    slug = _unique_slug(db, Category, _slugify(payload.slug or payload.name))
    cat = Category(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        image_url=payload.image_url,
        display_order=payload.display_order,
        is_active=payload.is_active,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return serialize_category(cat)


@router.put("/categories/{category_id}", response_model=CategoryOut)
def admin_update_category(
    category_id: int,
    payload: CategoryUpdate,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

    if payload.name is not None:
        cat.name = payload.name.strip()
    if payload.slug is not None:
        cat.slug = _unique_slug(db, Category, _slugify(payload.slug), exclude_id=cat.id)
    if payload.description is not None:
        cat.description = payload.description
    if payload.image_url is not None:
        cat.image_url = payload.image_url
    if payload.display_order is not None:
        cat.display_order = payload.display_order
    if payload.is_active is not None:
        cat.is_active = payload.is_active

    db.commit()
    db.refresh(cat)
    return serialize_category(cat)


@router.delete("/categories/{category_id}")
def admin_delete_category(
    category_id: int,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    if cat.products:
        cat.is_active = False
        db.commit()
        return {"message": "Category has existing products; deactivated instead of deleting."}
    db.delete(cat)
    db.commit()
    return {"message": "Category deleted."}


# --- Products ---
@router.get("/products", response_model=List[ProductOut])
def admin_list_products(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Product).options(
        joinedload(Product.category),
        joinedload(Product.variants),
        joinedload(Product.images),
        joinedload(Product.reviews),
    )
    if category_id:
        q = q.filter(Product.category_id == category_id)
    products = q.order_by(Product.display_order.asc(), Product.id.desc()).all()
    if search:
        term = search.strip().lower()
        products = [p for p in products if term in p.name.lower() or term in (p.slug or "").lower()]
    return [serialize_product(p, include_inactive_variants=True) for p in products]


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def admin_create_product(
    payload: ProductCreate,
    admin: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    cat = db.query(Category).filter(Category.id == payload.category_id).first()
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

    slug = _unique_slug(db, Product, _slugify(payload.slug or payload.name))
    product = Product(
        category_id=payload.category_id,
        name=payload.name.strip(),
        slug=slug,
        short_tagline=payload.short_tagline,
        description=payload.description,
        health_benefits=payload.health_benefits,
        nutritional_highlights=payload.nutritional_highlights,
        serving_size=payload.serving_size,
        suggested_uses=payload.suggested_uses,
        ingredients=payload.ingredients,
        storage_instructions=payload.storage_instructions,
        origin=payload.origin,
        badge=payload.badge,
        is_featured=payload.is_featured,
        is_best_seller=payload.is_best_seller,
        is_new_arrival=payload.is_new_arrival,
        is_gift_box=payload.is_gift_box,
        is_price_on_request=payload.is_price_on_request,
        is_active=payload.is_active,
        display_order=payload.display_order,
    )
    db.add(product)
    db.flush()

    has_default = any(v.is_default for v in payload.variants)
    for idx, v_in in enumerate(payload.variants):
        base_sku = v_in.sku or f"MRK-{slug[:8]}-{v_in.weight_label}".replace(" ", "")
        sku = _unique_sku(db, base_sku)
        variant = ProductVariant(
            product_id=product.id,
            weight_label=v_in.weight_label,
            weight_grams=v_in.weight_grams,
            sku=sku,
            price=v_in.price,
            discount_percent=v_in.discount_percent,
            cost_price=v_in.cost_price,
            stock_quantity=v_in.stock_quantity,
            low_stock_threshold=v_in.low_stock_threshold,
            is_default=v_in.is_default if has_default else (idx == 0),
            is_active=v_in.is_active,
        )
        db.add(variant)
        db.flush()
        if variant.stock_quantity > 0:
            record_stock_movement(
                db=db,
                variant=variant,
                movement_type="initial",
                quantity_change=variant.stock_quantity,
                previous_quantity=0,
                new_quantity=variant.stock_quantity,
                reason="Initial product variant stock",
                admin_user_id=admin.id,
            )

    has_primary = any(img.is_primary for img in payload.images)
    for idx, img_in in enumerate(payload.images):
        db.add(
            ProductImage(
                product_id=product.id,
                image_url=img_in.image_url,
                public_id=img_in.public_id,
                alt_text=img_in.alt_text or product.name,
                is_primary=img_in.is_primary if has_primary else (idx == 0),
                sort_order=img_in.sort_order or idx,
            )
        )

    db.commit()
    db.refresh(product)
    return serialize_product(product, include_inactive_variants=True)


@router.put("/products/{product_id}", response_model=ProductOut)
def admin_update_product(
    product_id: int,
    payload: ProductUpdate,
    admin: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    product = (
        db.query(Product)
        .options(joinedload(Product.variants), joinedload(Product.images))
        .filter(Product.id == product_id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    update_fields = [
        "category_id",
        "short_tagline",
        "description",
        "health_benefits",
        "nutritional_highlights",
        "serving_size",
        "suggested_uses",
        "ingredients",
        "storage_instructions",
        "origin",
        "badge",
        "is_featured",
        "is_best_seller",
        "is_new_arrival",
        "is_gift_box",
        "is_price_on_request",
        "is_active",
        "display_order",
    ]
    for field in update_fields:
        val = getattr(payload, field)
        if val is not None:
            setattr(product, field, val)

    if payload.name is not None:
        product.name = payload.name.strip()
    if payload.slug is not None:
        product.slug = _unique_slug(db, Product, _slugify(payload.slug), exclude_id=product.id)

    if payload.variants is not None:
        existing_map = {v.id: v for v in product.variants}
        incoming_ids = {v.id for v in payload.variants if v.id}
        for existing_id, existing_v in existing_map.items():
            if existing_id not in incoming_ids:
                # Deactivate if tied to orders, else delete
                has_orders = db.query(OrderItem).filter(OrderItem.variant_id == existing_id).first()
                if has_orders:
                    existing_v.is_active = False
                else:
                    db.delete(existing_v)

        has_default = any(v.is_default for v in payload.variants)
        for idx, v_in in enumerate(payload.variants):
            if v_in.id and v_in.id in existing_map:
                v = existing_map[v_in.id]
                prev_qty = v.stock_quantity
                v.weight_label = v_in.weight_label
                v.weight_grams = v_in.weight_grams
                if v_in.sku:
                    v.sku = _unique_sku(db, v_in.sku, exclude_id=v.id)
                v.price = v_in.price
                v.discount_percent = v_in.discount_percent
                v.cost_price = v_in.cost_price
                v.stock_quantity = v_in.stock_quantity
                v.low_stock_threshold = v_in.low_stock_threshold
                v.is_default = v_in.is_default if has_default else (idx == 0)
                v.is_active = v_in.is_active
                if v_in.stock_quantity != prev_qty:
                    record_stock_movement(
                        db=db,
                        variant=v,
                        movement_type="adjustment",
                        quantity_change=v_in.stock_quantity - prev_qty,
                        previous_quantity=prev_qty,
                        new_quantity=v_in.stock_quantity,
                        reason="Stock updated via product editor",
                        admin_user_id=admin.id,
                    )
            else:
                base_sku = v_in.sku or f"MRK-{product.slug[:8]}-{v_in.weight_label}".replace(" ", "")
                new_v = ProductVariant(
                    product_id=product.id,
                    weight_label=v_in.weight_label,
                    weight_grams=v_in.weight_grams,
                    sku=_unique_sku(db, base_sku),
                    price=v_in.price,
                    discount_percent=v_in.discount_percent,
                    cost_price=v_in.cost_price,
                    stock_quantity=v_in.stock_quantity,
                    low_stock_threshold=v_in.low_stock_threshold,
                    is_default=v_in.is_default if has_default else (idx == 0),
                    is_active=v_in.is_active,
                )
                db.add(new_v)
                db.flush()
                if new_v.stock_quantity > 0:
                    record_stock_movement(
                        db=db,
                        variant=new_v,
                        movement_type="initial",
                        quantity_change=new_v.stock_quantity,
                        previous_quantity=0,
                        new_quantity=new_v.stock_quantity,
                        reason="New variant added",
                        admin_user_id=admin.id,
                    )

    if payload.images is not None:
        for old_img in list(product.images):
            db.delete(old_img)
        db.flush()
        has_primary = any(img.is_primary for img in payload.images)
        for idx, img_in in enumerate(payload.images):
            db.add(
                ProductImage(
                    product_id=product.id,
                    image_url=img_in.image_url,
                    public_id=img_in.public_id,
                    alt_text=img_in.alt_text or product.name,
                    is_primary=img_in.is_primary if has_primary else (idx == 0),
                    sort_order=img_in.sort_order or idx,
                )
            )

    db.commit()
    db.refresh(product)
    return serialize_product(product, include_inactive_variants=True)


@router.delete("/products/{product_id}")
def admin_delete_or_deactivate_product(
    product_id: int,
    permanent: bool = Query(default=False),
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    has_orders = db.query(OrderItem).filter(OrderItem.product_id == product_id).first()
    if permanent and not has_orders:
        db.delete(product)
        db.commit()
        return {"message": "Product permanently deleted.", "deleted": True}

    product.is_active = False
    db.commit()
    return {"message": "Product deactivated (hidden from storefront).", "deleted": False}
