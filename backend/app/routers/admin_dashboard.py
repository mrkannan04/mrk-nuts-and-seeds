"""Admin dashboard overview analytics route."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import AdminUser
from app.services.auth_service import get_current_admin
from app.services.report_service import get_dashboard_overview

router = APIRouter(prefix="/admin/dashboard", tags=["Admin Dashboard"])


@router.get("/overview")
def dashboard_overview(
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return get_dashboard_overview(db)
