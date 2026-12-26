"""Application configuration loaded from environment variables."""
from functools import lru_cache
from pathlib import Path
import tempfile
from typing import List
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _normalize_db_url(raw: str) -> str:
    if raw.startswith("postgres://"):
        return "postgresql+psycopg2://" + raw[len("postgres://"):]
    return raw


def _resolve_database_url() -> tuple[str, str]:
    for key in ("DATABASE_URL", "POSTGRES_URL", "DATABASE_URL_UNPOOLED", "POSTGRES_PRISMA_URL"):
        val = os.getenv(key, "").strip()
        if val:
            return _normalize_db_url(val), key
    if os.getenv("VERCEL"):
        tmp_db = Path(tempfile.gettempdir()) / "mrk_vercel_preview.db"
        return f"sqlite:///{tmp_db.as_posix()}", "vercel_ephemeral_sqlite_fallback"
    return "postgresql+psycopg2://postgres:postgres@localhost:5432/mister_nuts_seeds", "default_local_postgres"


_RESOLVED_DB_URL, _DB_SOURCE = _resolve_database_url()


class Settings:
    """Centralized configuration settings for the FastAPI backend."""

    APP_NAME: str = os.getenv("APP_NAME", "Mr. K Nuts and Seeds")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    API_PREFIX: str = os.getenv("API_PREFIX", "/api")
    IS_VERCEL: bool = bool(os.getenv("VERCEL"))

    DATABASE_URL: str = _RESOLVED_DB_URL
    DB_SOURCE: str = _DB_SOURCE

    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY",
        "mrk-nuts-seeds-dev-secret-key-2026-change-in-production-9f8e7d6c",
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))

    CORS_ORIGINS_RAW: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    )

    @property
    def CORS_ORIGINS(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS_RAW.split(",") if o.strip()]
        for env_host in (os.getenv("VERCEL_URL"), os.getenv("VERCEL_BRANCH_URL")):
            if env_host:
                origins.append(f"https://{env_host.strip()}")
        return list(dict.fromkeys(origins))

    CLOUDINARY_URL: str = os.getenv("CLOUDINARY_URL", "").strip()
    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    CLOUDINARY_API_KEY: str = os.getenv("CLOUDINARY_API_KEY", "").strip()
    CLOUDINARY_API_SECRET: str = os.getenv("CLOUDINARY_API_SECRET", "").strip()
    CLOUDINARY_FOLDER: str = os.getenv("CLOUDINARY_FOLDER", "mister-nuts-and-seeds").strip()

    @property
    def cloudinary_enabled(self) -> bool:
        return bool(
            self.CLOUDINARY_URL
            or (self.CLOUDINARY_CLOUD_NAME and self.CLOUDINARY_API_KEY and self.CLOUDINARY_API_SECRET)
        )

    # On Vercel serverless runtime, deployment root is read-only; use OS temp dir (/tmp on Linux)
    UPLOAD_DIR: Path = (
        Path(tempfile.gettempdir()) / "mrk_uploads"
        if os.getenv("VERCEL")
        else BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
    )
    INVOICE_DIR: Path = (
        Path(tempfile.gettempdir()) / "mrk_invoices"
        if os.getenv("VERCEL")
        else BASE_DIR / os.getenv("INVOICE_DIR", "generated_invoices")
    )

    DEFAULT_ADMIN_EMAIL: str = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@misternutsandseeds.com")
    DEFAULT_ADMIN_PASSWORD: str = os.getenv("DEFAULT_ADMIN_PASSWORD", "Admin@MrK2026!")
    DEFAULT_ADMIN_NAME: str = os.getenv("DEFAULT_ADMIN_NAME", "Mr. K Administrator")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.INVOICE_DIR.mkdir(parents=True, exist_ok=True)
    return settings
