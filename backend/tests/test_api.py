"""Comprehensive API and business logic test suite for Mr. K Nuts and Seeds."""
import io
from PIL import Image

from app.config import get_settings


def _get_admin_token(client):
    settings = get_settings()
    resp = client.post(
        "/api/admin/auth/login",
        json={"email": settings.DEFAULT_ADMIN_EMAIL, "password": settings.DEFAULT_ADMIN_PASSWORD},
    )
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_public_storefront_and_catalog(client):
    resp = client.get("/api/public/storefront")
    assert resp.status_code == 200
    data = resp.json()
    assert data["settings"]["brand_name"] == "Mr. K Nuts and Seeds"
    assert len(data["categories"]) >= 5

    prod_resp = client.get("/api/public/products")
    assert prod_resp.status_code == 200
    products = prod_resp.json()
    # Verify products are grouped contiguously by category order (no scattered seeds/dates)
    from itertools import groupby
    grouped_cats = [k for k, _ in groupby(products, key=lambda x: x["category_slug"])]
    assert len(grouped_cats) == len(set(grouped_cats))
    assert grouped_cats == ["nuts", "seeds", "raisins", "dry-fruits", "dates", "honey-wellness", "gift-boxes"]
    slugs = {p["slug"] for p in products}
    expected_slugs = {
        "cashew",
        "badam-almond",
        "walnut",
        "pista",
        "mixed-nuts",
        "mixed-nuts-and-seeds",
        "pumpkin-seeds",
        "sunflower-seeds",
        "flax-seeds",
        "halim-seeds",
        "cucumber-seeds",
        "watermelon-seeds",
        "black-kishmish",
        "yellow-kishmish",
        "dry-fig",
        "dry-mixed-fruits",
        "dry-gooseberry",
        "himalaya-honey",
        "honey-gooseberry",
        "kimia-dates",
        "safawi-dates",
        "medjool-dates",
        "maryam-dates",
        "ajwa-dates",
        "local-seedless-dates",
        "black-semi-dry-dates",
    }
    assert expected_slugs.issubset(slugs)

    # Dates must be price-on-request (no fixed price)
    ajwa = next(p for p in products if p["slug"] == "ajwa-dates")
    assert ajwa["is_price_on_request"] is True
    assert ajwa["min_price"] == 0.0

    # Honey Amla 1 Whole Piece = ₹15
    honey_amla = next(p for p in products if p["slug"] == "honey-gooseberry")
    assert honey_amla["variants"][0]["weight_label"] == "1 Whole Piece"
    assert honey_amla["variants"][0]["final_price"] == 15.0

    # Filter & search
    search_resp = client.get("/api/public/products?search=kimia")
    assert search_resp.status_code == 200
    assert len(search_resp.json()) == 1
    assert search_resp.json()[0]["slug"] == "kimia-dates"


def test_server_side_pricing_and_whatsapp_checkout_and_stock_workflow(client):
    products = client.get("/api/public/products").json()
    cashew = next(p for p in products if p["slug"] == "cashew")
    # Pick 250g variant (₹350) so quantity=4 exceeds PURE10 minimum ₹999
    variant = next(v for v in cashew["variants"] if v["weight_label"] == "250g")
    assert variant["price"] == 350.0
    initial_stock = variant["stock_quantity"]

    # Quote with coupon PURE10
    quote_resp = client.post(
        "/api/public/cart/quote",
        json={
            "items": [{"variant_id": variant["id"], "quantity": 4}],
            "coupon_code": "PURE10",
        },
    )
    assert quote_resp.status_code == 200
    quote = quote_resp.json()
    assert quote["coupon_code"] == "PURE10"
    assert quote["discount_amount"] > 0
    assert quote["grand_total"] > 0

    # Place WhatsApp order (Pending; stock_policy = deduct_on_confirm)
    checkout_resp = client.post(
        "/api/public/checkout/whatsapp",
        json={
            "customer_name": "Kiran Rao",
            "mobile": "+91 99887 76655",
            "delivery_address": "12 Palm Grove, Indiranagar, Bengaluru",
            "notes": "Fresh batch please",
            "coupon_code": "PURE10",
            "items": [{"variant_id": variant["id"], "quantity": 4}],
        },
    )
    assert checkout_resp.status_code == 201
    checkout_data = checkout_resp.json()
    order = checkout_data["order"]
    assert order["status"] == "Pending"
    assert order["stock_deducted"] is False
    assert "Mr. K Nuts and Seeds" in checkout_data["whatsapp_message"]
    assert checkout_data["whatsapp_url"].startswith("https://wa.me/")

    # Stock unchanged while Pending
    cashew_after_pending = client.get("/api/public/products/cashew").json()
    v_pending = next(v for v in cashew_after_pending["variants"] if v["id"] == variant["id"])
    assert v_pending["stock_quantity"] == initial_stock

    # Prevent unauthorized admin access
    unauth = client.get("/api/admin/orders")
    assert unauth.status_code == 401

    # Admin confirms order -> stock deducts
    token = _get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    confirm_resp = client.patch(
        f"/api/admin/orders/{order['id']}/status",
        json={"status": "Confirmed", "note": "Verified on WhatsApp"},
        headers=headers,
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["status"] == "Confirmed"
    assert confirm_resp.json()["stock_deducted"] is True

    cashew_after_confirm = client.get("/api/public/products/cashew").json()
    v_confirm = next(v for v in cashew_after_confirm["variants"] if v["id"] == variant["id"])
    assert v_confirm["stock_quantity"] == initial_stock - 4

    # Cancel confirmed order -> stock restored
    cancel_resp = client.patch(
        f"/api/admin/orders/{order['id']}/status",
        json={"status": "Cancelled", "note": "Customer requested cancel"},
        headers=headers,
    )
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["stock_deducted"] is False
    cashew_after_cancel = client.get("/api/public/products/cashew").json()
    v_cancel = next(v for v in cashew_after_cancel["variants"] if v["id"] == variant["id"])
    assert v_cancel["stock_quantity"] == initial_stock


def test_prevent_overselling(client):
    products = client.get("/api/public/products").json()
    cashew = next(p for p in products if p["slug"] == "cashew")
    variant = cashew["variants"][0]
    too_many = variant["stock_quantity"] + 25

    resp = client.post(
        "/api/public/checkout/whatsapp",
        json={
            "customer_name": "Bulk Buyer",
            "mobile": "9811122233",
            "delivery_address": "100 MG Road, Pune",
            "items": [{"variant_id": variant["id"], "quantity": too_many}],
        },
    )
    assert resp.status_code == 400
    assert "Insufficient stock" in resp.json()["detail"]


def test_invoices_reports_and_settings(client):
    token = _get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Place an order first (no fake orders seeded by default!)
    products = client.get("/api/public/products").json()
    cashew = next(p for p in products if p["slug"] == "cashew")
    v_250 = next(v for v in cashew["variants"] if v["weight_label"] == "250g")
    created_ord = client.post(
        "/api/public/checkout/whatsapp",
        json={
            "customer_name": "Real Test Buyer",
            "mobile": "+919876543211",
            "delivery_address": "10 Botanical Street, Bengaluru",
            "items": [{"variant_id": v_250["id"], "quantity": 2}],
        },
    ).json()
    order_id = created_ord["order"]["id"]

    # Overview
    ov = client.get("/api/admin/dashboard/overview", headers=headers)
    assert ov.status_code == 200
    assert ov.json()["total_products"] >= 26
    assert ov.json()["total_orders"] == 1

    # PDF Invoice generation

    inv_gen = client.post(f"/api/admin/invoices/order/{order_id}/generate?regenerate=true", headers=headers)
    assert inv_gen.status_code == 200
    assert inv_gen.json()["invoice_number"].startswith("INV-MRK")

    pdf_resp = client.get(f"/api/admin/invoices/order/{order_id}/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content[:4] == b"%PDF"

    # Reports & exports
    for rtype in ["daily", "monthly", "product_wise", "customer_wise", "inventory", "profit_estimate"]:
        r = client.get(f"/api/admin/reports/{rtype}", headers=headers)
        assert r.status_code == 200
        assert len(r.json()["headers"]) >= 2

    xlsx = client.get("/api/admin/reports/product_wise/export?format=xlsx", headers=headers)
    assert xlsx.status_code == 200
    csv_exp = client.get("/api/admin/reports/inventory/export?format=csv", headers=headers)
    assert csv_exp.status_code == 200

    # Image upload validation & storage
    img = Image.new("RGB", (40, 40), color=(27, 59, 43))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    up_resp = client.post(
        "/api/admin/uploads/image",
        files={"file": ("test.png", buf, "image/png")},
        data={"subfolder": "products"},
        headers=headers,
    )
    assert up_resp.status_code == 200
    assert up_resp.json()["image_url"].startswith("/uploads/products/")

    # Settings update
    upd = client.put(
        "/api/admin/settings",
        json={"free_delivery_threshold": 1999, "delivery_charge": 90},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["free_delivery_threshold"] == 1999.0


def test_custom_mix_admin_crud_and_marketing(client):
    token = _get_admin_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Custom dry-fruit mix quote & checkout
    products = client.get("/api/public/products").json()
    v1 = products[0]["variants"][0]["id"]
    v2 = products[1]["variants"][0]["id"]

    mix_quote = client.post(
        "/api/public/cart/quote",
        json={
            "items": [
                {
                    "is_custom_mix": True,
                    "quantity": 1,
                    "custom_mix_weight_grams": 500,
                    "custom_mix_name": "Morning Energy Blend",
                    "custom_mix_items": [
                        {"variant_id": v1, "percentage": 60},
                        {"variant_id": v2, "percentage": 40},
                    ],
                }
            ]
        },
    )
    assert mix_quote.status_code == 200
    assert mix_quote.json()["items"][0]["is_custom_mix"] is True

    # Create category & product as admin
    cat_resp = client.post(
        "/api/admin/categories",
        json={"name": "Roasted Trail Mixes", "description": "Artisan roasted blends"},
        headers=headers,
    )
    assert cat_resp.status_code == 201
    cat_id = cat_resp.json()["id"]

    prod_resp = client.post(
        "/api/admin/products",
        json={
            "category_id": cat_id,
            "name": "Spiced Pecan Halves",
            "short_tagline": "Warm cinnamon roasted pecans",
            "description": "Small batch slow roasted pecans.",
            "health_benefits": ["Natural plant fats"],
            "nutritional_highlights": [{"label": "Energy", "value": "690 kcal"}],
            "suggested_uses": ["Salads"],
            "ingredients": "Pecans, cinnamon",
            "storage_instructions": "Store airtight",
            "variants": [
                {"weight_label": "200g", "weight_grams": 200, "price": 520, "stock_quantity": 15}
            ],
        },
        headers=headers,
    )
    assert prod_resp.status_code == 201
    assert prod_resp.json()["slug"] == "spiced-pecan-halves"

    # Inventory adjustment
    new_variant_id = prod_resp.json()["variants"][0]["id"]
    adj = client.post(
        "/api/admin/inventory/adjust",
        json={"variant_id": new_variant_id, "adjustment_type": "add", "quantity": 5, "reason": "Extra batch"},
        headers=headers,
    )
    assert adj.status_code == 200
    assert adj.json()["new_quantity"] == 20

    # Customer directory & contact submission
    contact = client.post(
        "/api/public/contact",
        json={"name": "Devika", "email": "devika@example.com", "message": "Bulk wedding hamper inquiry"},
    )
    assert contact.status_code == 201

    customers = client.get("/api/admin/customers", headers=headers)
    assert customers.status_code == 200
    assert isinstance(customers.json(), list)

