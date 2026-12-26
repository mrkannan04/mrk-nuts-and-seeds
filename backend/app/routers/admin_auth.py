"""Admin authentication and user role management routes."""
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import AdminUser
from app.schemas.auth import (
    AdminLoginRequest,
    AdminUserCreate,
    AdminUserOut,
    ChangePasswordRequest,
    TokenResponse,
)
from app.services.auth_service import (
    create_access_token,
    get_current_admin,
    hash_password,
    require_roles,
    verify_password,
)

router = APIRouter(prefix="/admin/auth", tags=["Admin Authentication"])


@router.post("/login", response_model=TokenResponse)
def admin_login(payload: AdminLoginRequest, db: Session = Depends(get_db)):
    admin = db.query(AdminUser).filter(AdminUser.email == payload.email.lower().strip()).first()
    if not admin or not verify_password(payload.password, admin.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This administrator account is deactivated.",
        )

    admin.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(admin)

    token = create_access_token(admin)
    return {"access_token": token, "token_type": "bearer", "admin": admin}


@router.get("/me", response_model=AdminUserOut)
def get_admin_profile(admin: AdminUser = Depends(get_current_admin)):
    return admin


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, admin.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    admin.hashed_password = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/users", response_model=List[AdminUserOut])
def list_admin_users(
    _: AdminUser = Depends(require_roles(["super_admin"])),
    db: Session = Depends(get_db),
):
    return db.query(AdminUser).order_by(AdminUser.id.asc()).all()


@router.post("/users", response_model=AdminUserOut, status_code=status.HTTP_201_CREATED)
def create_admin_user(
    payload: AdminUserCreate,
    _: AdminUser = Depends(require_roles(["super_admin"])),
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    if db.query(AdminUser).filter(AdminUser.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Admin email already exists.")
    user = AdminUser(
        email=email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/toggle", response_model=AdminUserOut)
def toggle_admin_user(
    user_id: int,
    current_admin: AdminUser = Depends(require_roles(["super_admin"])),
    db: Session = Depends(get_db),
):
    if user_id == current_admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own account.")
    user = db.query(AdminUser).filter(AdminUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin user not found.")
    user.is_active = not user.is_active
    db.commit()
    db.refresh(user)
    return user
