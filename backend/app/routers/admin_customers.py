"""Admin customer directory and purchase history routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.order import Customer, Order
from app.models.user import AdminUser
from app.schemas.order import CustomerSummaryOut
from app.services.auth_service import get_current_admin
from app.services.serializers import serialize_order

router = APIRouter(prefix="/admin/customers", tags=["Admin Customers"])


@router.get("", response_model=List[CustomerSummaryOut])
def list_customers(
    search: Optional[str] = Query(default=None),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    customers = db.query(Customer).options(joinedload(Customer.orders)).order_by(Customer.created_at.desc()).all()
    if search:
        term = search.strip().lower()
        customers = [
            c
            for c in customers
            if term in c.name.lower()
            or term in c.mobile.lower()
            or (c.email and term in c.email.lower())
        ]
    results = []
    for c in customers:
        non_cancelled = [o for o in c.orders if o.status != "Cancelled"]
        total_spent = round(sum(float(o.grand_total) for o in non_cancelled), 2)
        last_order_at = c.orders[0].created_at if c.orders else None
        results.append(
            {
                "id": c.id,
                "name": c.name,
                "mobile": c.mobile,
                "email": c.email,
                "default_address": c.default_address,
                "total_orders": len(c.orders),
                "total_spent": total_spent,
                "last_order_at": last_order_at,
                "created_at": c.created_at,
            }
        )
    return results


@router.get("/{customer_id}")
def get_customer_detail(
    customer_id: int,
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    customer = (
        db.query(Customer)
        .options(
            joinedload(Customer.orders).joinedload(Order.items),
            joinedload(Customer.orders).joinedload(Order.status_history),
            joinedload(Customer.orders).joinedload(Order.invoice),
        )
        .filter(Customer.id == customer_id)
        .first()
    )
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

    non_cancelled = [o for o in customer.orders if o.status != "Cancelled"]
    total_spent = round(sum(float(o.grand_total) for o in non_cancelled), 2)
    return {
        "customer": {
            "id": customer.id,
            "name": customer.name,
            "mobile": customer.mobile,
            "email": customer.email,
            "default_address": customer.default_address,
            "notes": customer.notes,
            "total_orders": len(customer.orders),
            "total_spent": total_spent,
            "created_at": customer.created_at,
        },
        "orders": [serialize_order(o) for o in customer.orders],
    }
