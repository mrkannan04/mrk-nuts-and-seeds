"""Admin order management routes."""
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.order import Order
from app.models.user import AdminUser
from app.schemas.order import OrderOut, OrderPaymentUpdateRequest, OrderStatusUpdateRequest
from app.services.auth_service import get_current_admin, require_roles
from app.services.order_service import update_order_status
from app.services.serializers import serialize_order

router = APIRouter(prefix="/admin/orders", tags=["Admin Orders"])


@router.get("", response_model=List[OrderOut])
def list_orders(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    payment_status: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Order).options(
        joinedload(Order.items),
        joinedload(Order.status_history),
        joinedload(Order.invoice),
    )
    if status_filter and status_filter != "All":
        q = q.filter(Order.status == status_filter)
    if payment_status and payment_status != "All":
        q = q.filter(Order.payment_status == payment_status)
    if date_from:
        dt_from = datetime.fromisoformat(date_from)
        q = q.filter(Order.created_at >= dt_from)
    if date_to:
        dt_to = datetime.fromisoformat(date_to)
        if len(date_to) == 10:
            dt_to = dt_to.replace(hour=23, minute=59, second=59)
        q = q.filter(Order.created_at <= dt_to)

    orders = q.order_by(Order.created_at.desc(), Order.id.desc()).all()
    if search:
        term = search.strip().lower()
        orders = [
            o
            for o in orders
            if term in o.order_number.lower()
            or term in o.customer_name.lower()
            or term in o.customer_mobile.lower()
        ]
    return [serialize_order(o) for o in orders]


@router.get("/{order_id}", response_model=OrderOut)
def get_order_detail(
    order_id: int,
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(
            joinedload(Order.items),
            joinedload(Order.status_history),
            joinedload(Order.invoice),
        )
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return serialize_order(order)


@router.patch("/{order_id}/status", response_model=OrderOut)
def change_order_status(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    admin: AdminUser = Depends(require_roles(["super_admin", "manager", "staff"])),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.status_history), joinedload(Order.invoice))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    updated = update_order_status(db, order, payload.status, payload.note, admin_user_id=admin.id)
    return serialize_order(updated)


@router.patch("/{order_id}/payment", response_model=OrderOut)
def change_payment_status(
    order_id: int,
    payload: OrderPaymentUpdateRequest,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.status_history), joinedload(Order.invoice))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    order.payment_status = payload.payment_status
    if order.invoice:
        order.invoice.payment_status = payload.payment_status
    db.commit()
    db.refresh(order)
    return serialize_order(order)
