"""Main FastAPI application entry point for Mr. K Nuts and Seeds."""
from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import ensure_db_initialized, SessionLocal
from app.models.product import Product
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

logger = logging.getLogger("mrk")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_db_initialized()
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
    db_ok = False
    product_count = 0
    db_error = None
    try:
        ensure_db_initialized()
        db = SessionLocal()
        try:
            product_count = db.query(Product).count()
            db_ok = True
        finally:
            db.close()
    except Exception as exc:
        db_error = str(exc).split("\n")[0][:240]

    return {
        "status": "ok" if db_ok else "degraded",
        "brand": settings.APP_NAME,
        "cloudinary_configured": settings.cloudinary_enabled,
        "database_connected": db_ok,
        "database_source": settings.DB_SOURCE,
        "product_count": product_count,
        "db_error": db_error,
    }
