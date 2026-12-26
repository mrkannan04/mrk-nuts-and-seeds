"""Admin invoice management, PDF generation, preview, print, and export routes."""
from typing import List
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.invoice import Invoice
from app.models.order import Order
from app.models.user import AdminUser
from app.schemas.order import InvoiceOut
from app.services.auth_service import get_current_admin, require_roles
from app.services.invoice_service import get_or_generate_invoice
from app.services.pricing_service import get_or_create_settings
from app.services.report_service import export_csv_bytes, export_excel_bytes, generate_report_data
from app.services.serializers import serialize_order

router = APIRouter(prefix="/admin/invoices", tags=["Admin Invoices"])


@router.get("", response_model=List[InvoiceOut])
def list_invoices(
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.order))
        .order_by(Invoice.invoice_date.desc(), Invoice.id.desc())
        .all()
    )
    return [
        {
            "id": inv.id,
            "invoice_number": inv.invoice_number,
            "order_id": inv.order_id,
            "order_number": inv.order.order_number if inv.order else None,
            "invoice_date": inv.invoice_date,
            "customer_name": inv.customer_name,
            "customer_mobile": inv.customer_mobile,
            "delivery_address": inv.delivery_address,
            "subtotal": float(inv.subtotal),
            "discount_amount": float(inv.discount_amount),
            "delivery_charge": float(inv.delivery_charge),
            "tax_rate": float(inv.tax_rate),
            "tax_amount": float(inv.tax_amount),
            "grand_total": float(inv.grand_total),
            "payment_status": inv.payment_status,
            "pdf_filename": inv.pdf_filename,
            "regenerated_count": inv.regenerated_count,
            "notes": inv.notes,
            "created_at": inv.created_at,
        }
        for inv in invoices
    ]


@router.get("/order/{order_id}/preview")
def preview_invoice(
    order_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    invoice, _ = get_or_generate_invoice(db, order_id, admin_user_id=admin.id, regenerate=False)
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.status_history), joinedload(Order.invoice))
        .filter(Order.id == order_id)
        .first()
    )
    biz = get_or_create_settings(db)
    return {
        "invoice": {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
            "payment_status": invoice.payment_status,
            "tax_rate": float(invoice.tax_rate),
            "regenerated_count": invoice.regenerated_count,
        },
        "order": serialize_order(order),
        "business": {
            "brand_name": biz.brand_name,
            "tagline": biz.tagline,
            "logo_url": biz.logo_url,
            "phone_number": biz.phone_number,
            "email": biz.email,
            "address": biz.address,
            "tax_label": biz.tax_label,
            "gst_number": biz.gst_number,
            "currency_symbol": biz.currency_symbol,
            "invoice_footer_note": biz.invoice_footer_note,
        },
    }


@router.post("/order/{order_id}/generate", response_model=InvoiceOut)
def generate_or_regenerate_invoice(
    order_id: int,
    regenerate: bool = Query(default=False),
    admin: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    invoice, _ = get_or_generate_invoice(db, order_id, admin_user_id=admin.id, regenerate=regenerate)
    return {
        "id": invoice.id,
        "invoice_number": invoice.invoice_number,
        "order_id": invoice.order_id,
        "order_number": invoice.order.order_number if invoice.order else None,
        "invoice_date": invoice.invoice_date,
        "customer_name": invoice.customer_name,
        "customer_mobile": invoice.customer_mobile,
        "delivery_address": invoice.delivery_address,
        "subtotal": float(invoice.subtotal),
        "discount_amount": float(invoice.discount_amount),
        "delivery_charge": float(invoice.delivery_charge),
        "tax_rate": float(invoice.tax_rate),
        "tax_amount": float(invoice.tax_amount),
        "grand_total": float(invoice.grand_total),
        "payment_status": invoice.payment_status,
        "pdf_filename": invoice.pdf_filename,
        "regenerated_count": invoice.regenerated_count,
        "notes": invoice.notes,
        "created_at": invoice.created_at,
    }


@router.get("/order/{order_id}/pdf")
def download_invoice_pdf(
    order_id: int,
    download: bool = Query(default=True),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    invoice, pdf_path = get_or_generate_invoice(db, order_id, admin_user_id=admin.id, regenerate=False)
    disposition = "attachment" if download else "inline"
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposition}; filename="{invoice.invoice_number}.pdf"'},
    )


@router.get("/export")
def export_invoices(
    format: str = Query(default="xlsx", pattern="^(csv|xlsx)$"),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    title, headers, rows, _ = generate_report_data(db, "invoices")
    if format == "csv":
        data = export_csv_bytes(headers, rows)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="invoices-report.csv"'},
        )
    data = export_excel_bytes(title, headers, rows)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="invoices-report.xlsx"'},
    )
