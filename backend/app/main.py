"""Main FastAPI application entry point for Mr. K Nuts and Seeds."""
from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, engine, SessionLocal
from app.routers import (
    admin_auth,
    admin_customers,
    admin_dashboard,
    admin_inventory,
    admin_invoices,
    admin_marketing,
    admin_orders,
    admin_products,
    admin_reports,
    admin_settings,
    public,
)
from app.seed import seed_database

logger = logging.getLogger("mrk")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Database initialization skipped/deferred on startup: %s", exc)
    yield


app = FastAPI(
    title="Mr. K Nuts and Seeds API",
    description="Production-ready e-commerce & inventory platform for premium nuts, seeds, dry fruits & dates.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")

api_prefix = settings.API_PREFIX
app.include_router(public.router, prefix=api_prefix)
app.include_router(admin_auth.router, prefix=api_prefix)
app.include_router(admin_dashboard.router, prefix=api_prefix)
app.include_router(admin_products.router, prefix=api_prefix)
app.include_router(admin_inventory.router, prefix=api_prefix)
app.include_router(admin_orders.router, prefix=api_prefix)
app.include_router(admin_customers.router, prefix=api_prefix)
app.include_router(admin_invoices.router, prefix=api_prefix)
app.include_router(admin_marketing.router, prefix=api_prefix)
app.include_router(admin_reports.router, prefix=api_prefix)
app.include_router(admin_settings.router, prefix=api_prefix)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "brand": settings.APP_NAME,
        "cloudinary_configured": settings.cloudinary_enabled,
    }
