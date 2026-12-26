"""Standalone test runner executing all backend API tests using FastAPI TestClient."""
import tempfile
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import Base, get_db
from app.main import app
from app.seed import seed_database
from tests.test_api import (
    test_custom_mix_admin_crud_and_marketing,
    test_invoices_reports_and_settings,
    test_prevent_overselling,
    test_public_storefront_and_catalog,
    test_server_side_pricing_and_whatsapp_checkout_and_stock_workflow,
)


def run_all():
    tests = [
        test_public_storefront_and_catalog,
        test_server_side_pricing_and_whatsapp_checkout_and_stock_workflow,
        test_prevent_overselling,
        test_invoices_reports_and_settings,
        test_custom_mix_admin_crud_and_marketing,
    ]
    for fn in tests:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            tmp_path = Path(tmp)
            db_file = tmp_path / "test_mrk.db"
            engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            seed_database(db)

            settings = get_settings()
            settings.INVOICE_DIR = tmp_path / "invoices"
            settings.INVOICE_DIR.mkdir(parents=True, exist_ok=True)
            settings.UPLOAD_DIR = tmp_path / "uploads"
            settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            settings.CLOUDINARY_URL = ""
            settings.CLOUDINARY_CLOUD_NAME = ""
            settings.CLOUDINARY_API_KEY = ""
            settings.CLOUDINARY_API_SECRET = ""

            def _override_get_db():
                try:
                    yield db
                finally:
                    pass

            app.dependency_overrides[get_db] = _override_get_db
            with TestClient(app) as tc:
                fn(tc)
            app.dependency_overrides.clear()
            db.close()
            engine.dispose()
        print(f"PASS: {fn.__name__}")
    print("ALL BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_all()
