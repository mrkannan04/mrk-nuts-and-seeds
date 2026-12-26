"""Inventory validation, atomic stock deduction/restoration, and movement audit trail."""
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.inventory import StockMovement
from app.models.order import Order
from app.models.product import ProductVariant


def record_stock_movement(
    db: Session,
    variant: ProductVariant,
    movement_type: str,
    quantity_change: int,
    previous_quantity: int,
    new_quantity: int,
    reason: str,
    order_id: Optional[int] = None,
    admin_user_id: Optional[int] = None,
) -> StockMovement:
    movement = StockMovement(
        product_id=variant.product_id,
        variant_id=variant.id,
        order_id=order_id,
        admin_user_id=admin_user_id,
        movement_type=movement_type,
        quantity_change=quantity_change,
        previous_quantity=previous_quantity,
        new_quantity=new_quantity,
        reason=reason,
    )
    db.add(movement)
    return movement


def adjust_variant_stock(
    db: Session,
    variant: ProductVariant,
    adjustment_type: str,
    quantity: int,
    reason: str,
    admin_user_id: Optional[int] = None,
) -> StockMovement:
    prev_qty = variant.stock_quantity
    if adjustment_type == "add":
        new_qty = prev_qty + quantity
        movement_type = "restock"
    elif adjustment_type == "remove":
        if prev_qty < quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot remove {quantity} units; only {prev_qty} units in stock for {variant.sku}.",
            )
        new_qty = prev_qty - quantity
        movement_type = "adjustment"
    elif adjustment_type == "set":
        new_qty = quantity
        movement_type = "adjustment"
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid adjustment type.")

    variant.stock_quantity = new_qty
    delta = new_qty - prev_qty
    return record_stock_movement(
        db=db,
        variant=variant,
        movement_type=movement_type,
        quantity_change=delta,
        previous_quantity=prev_qty,
        new_quantity=new_qty,
        reason=reason,
        admin_user_id=admin_user_id,
    )


def validate_order_stock(db: Session, order: Order) -> None:
    """Validate that every item in the order has sufficient stock before confirming."""
    for item in order.items:
        if item.is_custom_mix and item.custom_mix_details:
            for comp in item.custom_mix_details.get("components", []):
                variant = db.query(ProductVariant).filter(ProductVariant.id == comp["variant_id"]).first()
                if not variant or variant.stock_quantity < item.quantity:
                    avail = variant.stock_quantity if variant else 0
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Insufficient stock for custom mix ingredient '{comp['product_name']}' (available: {avail}, needed: {item.quantity}).",
                    )
        elif item.variant_id:
            variant = db.query(ProductVariant).filter(ProductVariant.id == item.variant_id).first()
            if not variant or variant.stock_quantity < item.quantity:
                avail = variant.stock_quantity if variant else 0
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Insufficient stock for {item.product_name} ({item.weight_label}). Available: {avail}, Requested: {item.quantity}.",
                )


def deduct_order_stock(db: Session, order: Order, admin_user_id: Optional[int] = None) -> None:
    if order.stock_deducted:
        return
    validate_order_stock(db, order)

    for item in order.items:
        if item.is_custom_mix and item.custom_mix_details:
            for comp in item.custom_mix_details.get("components", []):
                variant = (
                    db.query(ProductVariant)
                    .filter(ProductVariant.id == comp["variant_id"])
                    .with_for_update()
                    .first()
                )
                prev = variant.stock_quantity
                variant.stock_quantity = prev - item.quantity
                record_stock_movement(
                    db=db,
                    variant=variant,
                    movement_type="order_confirm",
                    quantity_change=-item.quantity,
                    previous_quantity=prev,
                    new_quantity=variant.stock_quantity,
                    reason=f"Custom Mix order {order.order_number} confirmed",
                    order_id=order.id,
                    admin_user_id=admin_user_id,
                )
        elif item.variant_id:
            variant = (
                db.query(ProductVariant)
                .filter(ProductVariant.id == item.variant_id)
                .with_for_update()
                .first()
            )
            prev = variant.stock_quantity
            variant.stock_quantity = prev - item.quantity
            record_stock_movement(
                db=db,
                variant=variant,
                movement_type="order_confirm",
                quantity_change=-item.quantity,
                previous_quantity=prev,
                new_quantity=variant.stock_quantity,
                reason=f"Order {order.order_number} confirmed",
                order_id=order.id,
                admin_user_id=admin_user_id,
            )

    order.stock_deducted = True


def restore_order_stock(db: Session, order: Order, admin_user_id: Optional[int] = None) -> None:
    if not order.stock_deducted:
        return

    for item in order.items:
        if item.is_custom_mix and item.custom_mix_details:
            for comp in item.custom_mix_details.get("components", []):
                variant = db.query(ProductVariant).filter(ProductVariant.id == comp["variant_id"]).first()
                if variant:
                    prev = variant.stock_quantity
                    variant.stock_quantity = prev + item.quantity
                    record_stock_movement(
                        db=db,
                        variant=variant,
                        movement_type="order_cancel",
                        quantity_change=item.quantity,
                        previous_quantity=prev,
                        new_quantity=variant.stock_quantity,
                        reason=f"Custom Mix order {order.order_number} cancelled",
                        order_id=order.id,
                        admin_user_id=admin_user_id,
                    )
        elif item.variant_id:
            variant = db.query(ProductVariant).filter(ProductVariant.id == item.variant_id).first()
            if variant:
                prev = variant.stock_quantity
                variant.stock_quantity = prev + item.quantity
                record_stock_movement(
                    db=db,
                    variant=variant,
                    movement_type="order_cancel",
                    quantity_change=item.quantity,
                    previous_quantity=prev,
                    new_quantity=variant.stock_quantity,
                    reason=f"Order {order.order_number} cancelled",
                    order_id=order.id,
                    admin_user_id=admin_user_id,
                )

    order.stock_deducted = False
