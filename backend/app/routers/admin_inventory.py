"""Admin inventory management and stock movement history routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.inventory import StockMovement
from app.models.product import ProductVariant
from app.models.user import AdminUser
from app.schemas.product import StockAdjustmentRequest, StockMovementOut
from app.services.auth_service import get_current_admin, require_roles
from app.services.inventory_service import adjust_variant_stock
from app.services.pricing_service import variant_final_price

router = APIRouter(prefix="/admin/inventory", tags=["Admin Inventory"])


@router.get("")
def list_inventory(
    low_stock_only: bool = Query(default=False),
    search: Optional[str] = Query(default=None),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    variants = (
        db.query(ProductVariant)
        .options(joinedload(ProductVariant.product))
        .order_by(ProductVariant.stock_quantity.asc(), ProductVariant.id.asc())
        .all()
    )
    results = []
    for v in variants:
        p = v.product
        is_low = v.stock_quantity <= v.low_stock_threshold
        if low_stock_only and not is_low:
            continue
        if search:
            term = search.strip().lower()
            if term not in (p.name.lower() if p else "") and term not in v.sku.lower():
                continue
        results.append(
            {
                "variant_id": v.id,
                "product_id": v.product_id,
                "product_name": p.name if p else "",
                "category_name": p.category.name if p and p.category else "",
                "weight_label": v.weight_label,
                "sku": v.sku,
                "price": float(v.price),
                "final_price": float(variant_final_price(v)),
                "cost_price": float(v.cost_price or 0),
                "stock_quantity": v.stock_quantity,
                "low_stock_threshold": v.low_stock_threshold,
                "is_low_stock": is_low,
                "is_out_of_stock": v.stock_quantity == 0,
                "is_active": v.is_active and (p.is_active if p else True),
            }
        )
    return results


@router.post("/adjust", response_model=StockMovementOut)
def adjust_stock(
    payload: StockAdjustmentRequest,
    admin: AdminUser = Depends(require_roles(["super_admin", "manager", "staff"])),
    db: Session = Depends(get_db),
):
    variant = db.query(ProductVariant).filter(ProductVariant.id == payload.variant_id).first()
    if not variant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product variant not found.")

    movement = adjust_variant_stock(
        db=db,
        variant=variant,
        adjustment_type=payload.adjustment_type,
        quantity=payload.quantity,
        reason=payload.reason,
        admin_user_id=admin.id,
    )
    db.commit()
    db.refresh(movement)
    return {
        "id": movement.id,
        "product_id": movement.product_id,
        "product_name": variant.product.name if variant.product else None,
        "variant_id": movement.variant_id,
        "weight_label": variant.weight_label,
        "sku": variant.sku,
        "order_id": movement.order_id,
        "movement_type": movement.movement_type,
        "quantity_change": movement.quantity_change,
        "previous_quantity": movement.previous_quantity,
        "new_quantity": movement.new_quantity,
        "reason": movement.reason,
        "created_at": movement.created_at,
    }


@router.get("/movements", response_model=List[StockMovementOut])
def list_stock_movements(
    variant_id: Optional[int] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = db.query(StockMovement).options(joinedload(StockMovement.variant))
    if variant_id:
        q = q.filter(StockMovement.variant_id == variant_id)
    movements = q.order_by(StockMovement.created_at.desc(), StockMovement.id.desc()).limit(limit).all()
    return [
        {
            "id": m.id,
            "product_id": m.product_id,
            "product_name": m.variant.product.name if m.variant and m.variant.product else None,
            "variant_id": m.variant_id,
            "weight_label": m.variant.weight_label if m.variant else None,
            "sku": m.variant.sku if m.variant else None,
            "order_id": m.order_id,
            "movement_type": m.movement_type,
            "quantity_change": m.quantity_change,
            "previous_quantity": m.previous_quantity,
            "new_quantity": m.new_quantity,
            "reason": m.reason,
            "created_at": m.created_at,
        }
        for m in movements
    ]
