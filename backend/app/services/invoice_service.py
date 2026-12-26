"""Professional PDF invoice generation service using ReportLab."""
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import HTTPException, status
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.invoice import Invoice
from app.models.order import Order
from app.services.pricing_service import get_or_create_settings

FOREST_GREEN = colors.HexColor("#1B3B2B")
MUTED_GOLD = colors.HexColor("#C49A45")
WARM_CREAM = colors.HexColor("#FAF6EE")
SOFT_BORDER = colors.HexColor("#E2D9C8")
CHARCOAL = colors.HexColor("#221E1A")
SLATE_GRAY = colors.HexColor("#5C5852")


def _generate_invoice_number(db: Session, prefix: str) -> str:
    year = datetime.now(timezone.utc).strftime("%Y")
    base = f"{prefix}-{year}-"
    count = db.query(Invoice).filter(Invoice.invoice_number.like(f"{base}%")).count()
    seq = count + 1
    candidate = f"{base}{seq:04d}"
    while db.query(Invoice).filter(Invoice.invoice_number == candidate).first():
        seq += 1
        candidate = f"{base}{seq:04d}"
    return candidate


def _resolve_local_logo(logo_url: Optional[str]) -> Optional[Path]:
    if not logo_url:
        return None
    settings = get_settings()
    if logo_url.startswith("/uploads/"):
        rel = logo_url[len("/uploads/"):]
        candidate = settings.UPLOAD_DIR / rel
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def render_invoice_pdf(invoice: Invoice, order: Order, biz) -> Path:
    settings = get_settings()
    filename = f"{invoice.invoice_number}.pdf"
    pdf_path = settings.INVOICE_DIR / filename
    sym = biz.currency_symbol or "Rs."
    # ReportLab Helvetica may not render ₹ glyph reliably on all viewers unless font supports it;
    # Use "INR " / "Rs." if ₹ is currency symbol so PDF text never shows boxes.
    pdf_sym = "Rs. " if sym == "₹" else f"{sym}"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    brand_style = ParagraphStyle(
        "BrandTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=FOREST_GREEN,
        spaceAfter=2,
    )
    tagline_style = ParagraphStyle(
        "Tagline",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=9.5,
        textColor=MUTED_GOLD,
        spaceAfter=4,
    )
    small_muted = ParagraphStyle(
        "SmallMuted",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=SLATE_GRAY,
    )
    section_label = ParagraphStyle(
        "SectionLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        textColor=FOREST_GREEN,
        spaceAfter=3,
    )
    normal_body = ParagraphStyle(
        "NormalBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=CHARCOAL,
    )

    elements = []

    # Header band with optional logo
    logo_path = _resolve_local_logo(biz.logo_url)
    left_header = []
    if logo_path:
        try:
            left_header.append(RLImage(str(logo_path), width=26 * mm, height=16 * mm, kind="proportional"))
            left_header.append(Spacer(1, 3))
        except Exception:
            pass
    left_header.append(Paragraph(biz.brand_name, brand_style))
    left_header.append(Paragraph(biz.tagline, tagline_style))
    left_header.append(
        Paragraph(
            f"{biz.address}<br/>Phone: {biz.phone_number} | Email: {biz.email}"
            + (f"<br/>{biz.tax_label} Reg: {biz.gst_number}" if biz.gst_number else ""),
            small_muted,
        )
    )

    inv_date_str = invoice.invoice_date.strftime("%d %b %Y")
    right_header = [
        Paragraph(
            "<font size='16' color='#1B3B2B'><b>TAX INVOICE</b></font>",
            ParagraphStyle("InvHeading", alignment=2, leading=20),
        ),
        Spacer(1, 4),
        Paragraph(
            f"<b>Invoice No:</b> {invoice.invoice_number}<br/>"
            f"<b>Invoice Date:</b> {inv_date_str}<br/>"
            f"<b>Order ID:</b> {order.order_number}<br/>"
            f"<b>Order Status:</b> {order.status}<br/>"
            f"<b>Payment Status:</b> {invoice.payment_status}",
            ParagraphStyle("InvMeta", parent=normal_body, alignment=2, fontSize=9, leading=13),
        ),
    ]

    header_table = Table([[left_header, right_header]], colWidths=[108 * mm, 70 * mm])
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LINEBELOW", (0, 0), (-1, 0), 1.5, MUTED_GOLD),
            ]
        )
    )
    elements.append(header_table)
    elements.append(Spacer(1, 10))

    # Customer & Delivery Details
    bill_to = [
        Paragraph("BILL TO / DELIVER TO", section_label),
        Paragraph(
            f"<b>{invoice.customer_name}</b><br/>"
            f"Mobile: {invoice.customer_mobile}<br/>"
            f"{invoice.delivery_address}",
            normal_body,
        ),
    ]
    order_notes = [
        Paragraph("ORDER DETAILS", section_label),
        Paragraph(
            f"Payment Method: {order.payment_method}<br/>"
            f"Coupon: {order.coupon_code or 'None'}<br/>"
            f"Notes: {order.notes or 'Standard luxury gift-safe packaging'}",
            normal_body,
        ),
    ]
    info_table = Table([[bill_to, order_notes]], colWidths=[95 * mm, 83 * mm])
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), WARM_CREAM),
                ("BOX", (0, 0), (-1, -1), 0.75, SOFT_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(info_table)
    elements.append(Spacer(1, 14))

    # Line items table
    item_rows = [["#", "Product Description", "Weight", "Qty", "Unit Price", "Item Total"]]
    for idx, item in enumerate(order.items, start=1):
        desc = item.product_name
        if item.is_custom_mix and item.custom_mix_details:
            comps = ", ".join(
                f"{c['product_name']} ({c['percentage']}%)"
                for c in item.custom_mix_details.get("components", [])
            )
            desc = f"{item.product_name}<br/><font size='7.5' color='#5C5852'>{comps}</font>"
        item_rows.append(
            [
                str(idx),
                Paragraph(desc, normal_body),
                item.weight_label,
                str(item.quantity),
                f"{pdf_sym}{float(item.unit_price):,.2f}",
                f"{pdf_sym}{float(item.line_total):,.2f}",
            ]
        )

    items_table = Table(
        item_rows,
        colWidths=[10 * mm, 76 * mm, 26 * mm, 14 * mm, 26 * mm, 26 * mm],
        repeatRows=1,
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), FOREST_GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (1, 0), (2, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, WARM_CREAM]),
                ("GRID", (0, 0), (-1, -1), 0.5, SOFT_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(items_table)
    elements.append(Spacer(1, 12))

    # Totals summary aligned right
    totals_rows = [
        ["Subtotal", f"{pdf_sym}{float(invoice.subtotal):,.2f}"],
    ]
    if float(invoice.discount_amount) > 0:
        totals_rows.append(["Discount", f"-{pdf_sym}{float(invoice.discount_amount):,.2f}"])
    totals_rows.append(
        [
            "Delivery Charges",
            "FREE" if float(invoice.delivery_charge) == 0 else f"{pdf_sym}{float(invoice.delivery_charge):,.2f}",
        ]
    )
    totals_rows.append(
        [
            f"{biz.tax_label} ({float(invoice.tax_rate):g}%)",
            f"{pdf_sym}{float(invoice.tax_amount):,.2f}",
        ]
    )
    totals_rows.append(["Grand Total", f"{pdf_sym}{float(invoice.grand_total):,.2f}"])

    totals_table = Table(totals_rows, colWidths=[44 * mm, 32 * mm], hAlign="RIGHT")
    totals_table.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTSIZE", (0, 0), (-1, -2), 9.5),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, -1), (-1, -1), 11),
                ("BACKGROUND", (0, -1), (-1, -1), FOREST_GREEN),
                ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
                ("LINEABOVE", (0, -1), (-1, -1), 1, MUTED_GOLD),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(totals_table)
    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph(
            f"<i>{biz.invoice_footer_note}</i>",
            ParagraphStyle("FooterNote", parent=small_muted, alignment=1),
        )
    )

    doc.build(elements)
    invoice.pdf_filename = filename
    return pdf_path


def get_or_generate_invoice(
    db: Session,
    order_id: int,
    admin_user_id: Optional[int] = None,
    regenerate: bool = False,
) -> tuple[Invoice, Path]:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    biz = get_or_create_settings(db)
    invoice = db.query(Invoice).filter(Invoice.order_id == order.id).first()
    settings = get_settings()

    if not invoice:
        invoice = Invoice(
            invoice_number=_generate_invoice_number(db, biz.invoice_prefix or "INV-MRK"),
            order_id=order.id,
            invoice_date=datetime.now(timezone.utc),
            customer_name=order.customer_name,
            customer_mobile=order.customer_mobile,
            delivery_address=order.delivery_address,
            subtotal=order.subtotal,
            discount_amount=order.discount_amount,
            delivery_charge=order.delivery_charge,
            tax_rate=biz.tax_rate,
            tax_amount=order.tax_amount,
            grand_total=order.grand_total,
            payment_status=order.payment_status,
            created_by_admin_id=admin_user_id,
        )
        db.add(invoice)
        db.flush()
        pdf_path = render_invoice_pdf(invoice, order, biz)
        db.commit()
        db.refresh(invoice)
        return invoice, pdf_path

    # Sync payment status & snapshot if regenerated or PDF missing
    invoice.payment_status = order.payment_status
    pdf_path = settings.INVOICE_DIR / (invoice.pdf_filename or f"{invoice.invoice_number}.pdf")
    if regenerate or not pdf_path.exists():
        if regenerate:
            invoice.regenerated_count += 1
            invoice.invoice_date = datetime.now(timezone.utc)
        invoice.customer_name = order.customer_name
        invoice.customer_mobile = order.customer_mobile
        invoice.delivery_address = order.delivery_address
        invoice.subtotal = order.subtotal
        invoice.discount_amount = order.discount_amount
        invoice.delivery_charge = order.delivery_charge
        invoice.tax_amount = order.tax_amount
        invoice.grand_total = order.grand_total
        pdf_path = render_invoice_pdf(invoice, order, biz)
    db.commit()
    db.refresh(invoice)
    return invoice, pdf_path
