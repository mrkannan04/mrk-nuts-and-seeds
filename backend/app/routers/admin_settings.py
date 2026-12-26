"""Admin business settings routes."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import AdminUser
from app.schemas.settings import BusinessSettingsOut, BusinessSettingsUpdate
from app.services.auth_service import get_current_admin, require_roles
from app.services.pricing_service import get_or_create_settings

router = APIRouter(prefix="/admin/settings", tags=["Admin Settings"])


@router.get("", response_model=BusinessSettingsOut)
def get_business_settings(
    _: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    return get_or_create_settings(db)


@router.put("", response_model=BusinessSettingsOut)
def update_business_settings(
    payload: BusinessSettingsUpdate,
    _: AdminUser = Depends(require_roles(["super_admin", "manager"])),
    db: Session = Depends(get_db),
):
    biz = get_or_create_settings(db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(biz, field, value)
    db.commit()
    db.refresh(biz)
    return biz
