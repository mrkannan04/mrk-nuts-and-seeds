"""Admin sales, inventory, customer, expense, and profit reporting routes with Excel/CSV export."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import AdminUser
from app.services.auth_service import get_current_admin
from app.services.report_service import export_csv_bytes, export_excel_bytes, generate_report_data

router = APIRouter(prefix="/admin/reports", tags=["Admin Reports"])

ALLOWED_REPORTS = {
    "daily",
    "weekly",
    "monthly",
    "annual",
    "product_wise",
    "customer_wise",
    "order_status",
    "inventory",
    "expenses",
    "profit_estimate",
    "invoices",
}


@router.get("/{report_type}")
def get_report(
    report_type: str,
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if report_type not in ALLOWED_REPORTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported report type.")
    title, headers, rows, summary = generate_report_data(db, report_type)
    return {
        "report_type": report_type,
        "title": title,
        "headers": headers,
        "rows": rows,
        "summary": summary,
    }


@router.get("/{report_type}/export")
def export_report(
    report_type: str,
    format: str = Query(default="xlsx", pattern="^(csv|xlsx)$"),
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if report_type not in ALLOWED_REPORTS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported report type.")
    title, headers, rows, _ = generate_report_data(db, report_type)
    filename = f"mrk-{report_type}-report.{format}"
    if format == "csv":
        content = export_csv_bytes(headers, rows)
        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    content = export_excel_bytes(title, headers, rows)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
