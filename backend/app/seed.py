"""Idempotent database seed script for Mr. K Nuts and Seeds."""
from decimal import Decimal
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.category import Category
from app.models.inventory import StockMovement
from app.models.marketing import Banner, Coupon, Testimonial
from app.models.product import Product, ProductImage, ProductVariant
from app.models.settings import BusinessSettings
from app.models.user import AdminUser
from app.services.auth_service import hash_password


def _weight_variants(
    sku_prefix: str,
    rate_1kg: float,
    cost_ratio: float = 0.65,
    default_label: str = "250g",
    stock_base: int = 40,
):
    """Build 100g, 250g, 500g, and 1kg variants converted directly from the 1kg rate."""
    specs = [
        ("100g", 100, "100"),
        ("250g", 250, "250"),
        ("500g", 500, "500"),
        ("1kg", 1000, "1KG"),
    ]
    out = []
    for label, grams, code in specs:
        price = round(rate_1kg * grams / 1000.0, 2)
        cost = round(price * cost_ratio, 2)
        out.append((label, grams, f"{sku_prefix}-{code}", price, 0, cost, stock_base, label == default_label))
    return out


def _enquiry_variants(sku_prefix: str, default_label: str = "500g", stock_base: int = 40):
    """Build 100g, 250g, 500g, and 1kg weight options for seasonal-price-on-request dates."""
    specs = [
        ("100g", 100, "100"),
        ("250g", 250, "250"),
        ("500g", 500, "500"),
        ("1kg", 1000, "1KG"),
    ]
    return [
        (label, grams, f"{sku_prefix}-{code}", 0, 0, 0, stock_base, label == default_label)
        for label, grams, code in specs
    ]


def seed_database(db: Session) -> None:
    settings = get_settings()

    # 1. Super Admin
    admin = db.query(AdminUser).filter(AdminUser.email == settings.DEFAULT_ADMIN_EMAIL).first()
    if not admin:
        admin = AdminUser(
            email=settings.DEFAULT_ADMIN_EMAIL,
            full_name=settings.DEFAULT_ADMIN_NAME,
            hashed_password=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
            role="super_admin",
            is_active=True,
        )
        db.add(admin)
        db.flush()

    # 2. Business Settings
    biz = db.query(BusinessSettings).first()
    if not biz:
        biz = BusinessSettings(
            brand_name="Mr. K Nuts and Seeds",
            tagline="Pure Goodness. Naturally Better.",
            logo_url="/images/brand-logo.png",
            announcement_text="Complimentary shipping on orders above ₹1,499 • Use code PURE10 for 10% off",
            whatsapp_number="919876543210",
            phone_number="+91 98765 43210",
            email="hello@misternutsandseeds.com",
            address="42 Botanical Market Road, Indiranagar, Bengaluru, Karnataka 560038",
            delivery_charge=Decimal("75.00"),
            free_delivery_threshold=Decimal("1499.00"),
            tax_rate=Decimal("5.00"),
            tax_label="GST",
            gst_number="29AABCM1234F1Z5",
            invoice_prefix="INV-MRK",
            invoice_footer_note="Thank you for choosing Mr. K Nuts and Seeds — Pure Goodness. Naturally Better.",
            currency_code="INR",
            currency_symbol="₹",
            stock_policy="deduct_on_confirm",
            social_links={
                "instagram": "https://instagram.com/mrknutsandseeds",
                "facebook": "https://facebook.com/mrknutsandseeds",
                "youtube": "https://youtube.com/@mrknutsandseeds",
            },
        )
        db.add(biz)
        db.flush()

    # Skip seeding catalog if categories already exist
    if db.query(Category).count() > 0:
        db.commit()
        return

    # 3. Categories
    category_specs = [
        ("Nuts", "nuts", "Whole hand-graded cashews, badam almonds, walnuts, salted roasted pistachios & mixed nuts.", "/images/cat-nuts.png", 1),
        ("Seeds", "seeds", "Nutrient-rich pumpkin, sunflower, flax, halim, cucumber, watermelon seeds & mixed nuts and seeds.", "/images/prod-pumpkin-seeds.png", 2),
        ("Raisins", "raisins", "Sun-dried seedless black and golden yellow raisins rich in natural sweetness.", "/images/cat-raisins.png", 3),
        ("Dry Fruits", "dry-fruits", "Wholesome dry figs, tropical dry mixed fruits, and sun-dried Indian gooseberries.", "/images/prod-dry-mixed-fruits.png", 4),
        ("Dates", "dates", "Single-origin Kimia, Safawi, Medjool, Maryam, Ajwa, Local Seedless & Black Semi-Dry dates.", "/images/cat-dates.png", 5),
        ("Honey & Wellness", "honey-wellness", "Pure Himalaya honey and whole gooseberry steeped in raw honey.", "/images/prod-himalaya-honey.png", 6),
        ("Gift Boxes", "gift-boxes", "Handcrafted keepsake hampers curated for celebrations & corporate gifting.", "/images/cat-gift-boxes.png", 7),
    ]
    cat_map = {}
    for name, slug, desc, img, order_idx in category_specs:
        c = Category(name=name, slug=slug, description=desc, image_url=img, display_order=order_idx, is_active=True)
        db.add(c)
        db.flush()
        cat_map[slug] = c

    # 4. Complete Product Catalogue (No fake orders/customers/expenses)
    products_data = [
        # NUTS
        {
            "category": "nuts",
            "name": "Cashew (W240 Whole)",
            "slug": "cashew",
            "short_tagline": "Creamy jumbo whole cashews • ₹1,400 / 1kg",
            "description": "Carefully hand-sorted W240 whole cashew kernels harvested from coastal orchards. Slow-dried without oil or artificial polish to preserve their delicate sweetness and crisp snap.",
            "health_benefits": [
                "Natural source of plant-based protein and copper",
                "Rich in monounsaturated fats for balanced daily nutrition",
                "Provides magnesium and zinc to support everyday vitality",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "553 kcal"},
                {"label": "Protein", "value": "18.2 g"},
                {"label": "Total Fat", "value": "43.8 g"},
                {"label": "Dietary Fiber", "value": "3.3 g"},
                {"label": "Magnesium", "value": "292 mg"},
            ],
            "suggested_uses": ["Everyday snacking", "Rich gravies & kheer", "Roasted trail mixes", "Homemade cashew butter"],
            "ingredients": "100% Whole W240 Cashew Kernels (Anacardium occidentale).",
            "storage_instructions": "Store in an airtight glass jar in a cool, dry place away from sunlight.",
            "origin": "Goa & Sindhudurg, India",
            "badge": "₹1,400 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-cashew.png",
            "variants": _weight_variants("MRK-CAS", 1400, default_label="250g", stock_base=45),
        },
        {
            "category": "nuts",
            "name": "Badam / Almond",
            "slug": "badam-almond",
            "short_tagline": "Crunchy, oil-rich whole almonds • ₹1,600 / 1kg",
            "description": "Unbleached, raw whole almonds selected for uniform kernel size and high natural almond-oil content. Ideal for overnight soaking, badam milk, and gourmet baking.",
            "health_benefits": [
                "Rich in Vitamin E, a natural antioxidant",
                "High in dietary fiber and plant protein",
                "Zero cholesterol and naturally low in sodium",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "579 kcal"},
                {"label": "Protein", "value": "21.2 g"},
                {"label": "Dietary Fiber", "value": "12.5 g"},
                {"label": "Vitamin E", "value": "25.6 mg"},
                {"label": "Calcium", "value": "269 mg"},
            ],
            "suggested_uses": ["Overnight soaked morning snack", "Homemade badam milk", "Granola & smoothies", "Festive mithai"],
            "ingredients": "100% Raw Whole Almonds (Prunus dulcis).",
            "storage_instructions": "Keep sealed in an airtight container in a cool pantry or refrigerate.",
            "origin": "Kashmir & Reserve Selection",
            "badge": "₹1,600 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-almond.png",
            "variants": _weight_variants("MRK-ALM", 1600, default_label="250g", stock_base=50),
        },
        {
            "category": "nuts",
            "name": "Walnut (Snow-White Kernels)",
            "slug": "walnut",
            "short_tagline": "Delicate light-halves Kashmiri akhrot • ₹1,400 / 1kg",
            "description": "Fresh-crop Kashmiri walnut halves cracked carefully to keep the delicate butterfly shape intact. Naturally mild and never bitter.",
            "health_benefits": [
                "Rich plant-based source of Omega-3 (ALA) fatty acids",
                "Contains polyphenols and natural antioxidants",
                "Supports satiety with protein and dietary fiber",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "654 kcal"},
                {"label": "Protein", "value": "15.2 g"},
                {"label": "Omega-3 (ALA)", "value": "9.1 g"},
                {"label": "Dietary Fiber", "value": "6.7 g"},
                {"label": "Manganese", "value": "3.4 mg"},
            ],
            "suggested_uses": ["Morning oatmeal & yogurt bowls", "Banana walnut bread", "Salads & pesto", "Soaked daily handful"],
            "ingredients": "100% Natural Light-Half Walnut Kernels.",
            "storage_instructions": "Refrigerate in an airtight container to protect delicate Omega-3 oils.",
            "origin": "Pampore & Anantnag, Kashmir",
            "badge": "₹1,400 / kg",
            "is_featured": True,
            "is_new_arrival": True,
            "image": "/images/prod-walnut.png",
            "variants": _weight_variants("MRK-WAL", 1400, default_label="250g", stock_base=32),
        },
        {
            "category": "nuts",
            "name": "Salted Roasted Pista",
            "slug": "pista",
            "short_tagline": "Naturally open emerald Iranian pistachios • ₹2,000 / 1kg",
            "description": "Sun-ripened pistachios dry-roasted in small batches with a delicate pinch of sea salt. Vibrant emerald kernels in easy-to-open shells.",
            "health_benefits": [
                "Good source of Vitamin B6 and potassium",
                "High protein-to-calorie ratio among tree nuts",
                "Contains lutein and zeaxanthin antioxidants",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "562 kcal"},
                {"label": "Protein", "value": "20.2 g"},
                {"label": "Dietary Fiber", "value": "10.3 g"},
                {"label": "Potassium", "value": "1025 mg"},
                {"label": "Vitamin B6", "value": "1.7 mg"},
            ],
            "suggested_uses": ["Mindful afternoon snacking", "Kulfi, phirni & baklava garnish", "Festive serving bowls"],
            "ingredients": "98.5% Roasted In-Shell Pistachios, 1.5% Natural Sea Salt.",
            "storage_instructions": "Store tightly sealed in a cool, dry jar to retain crispness.",
            "origin": "Iranian Reserve",
            "badge": "₹2,000 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-pista.png",
            "variants": _weight_variants("MRK-PIS", 2000, default_label="250g", stock_base=34),
        },
        {
            "category": "nuts",
            "name": "Mixed Nuts (Premium Assortment)",
            "slug": "mixed-nuts",
            "short_tagline": "Pure whole Cashews, Badam, Walnuts & Pistachios • ₹1,400 / 1kg",
            "description": "A luxury tree-nut blend combining W240 Cashews, Reserve Badam Almonds, Kashmiri Walnut Halves, and Pistachio Kernels—zero fillers, raisins, or added salt.",
            "health_benefits": [
                "Complete spectrum of plant proteins, Vitamin E & Omega-3 fats",
                "Naturally low-carb, unsweetened daily vitality handful",
                "Rich in magnesium, copper, and potassium",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "588 kcal"},
                {"label": "Protein", "value": "19.5 g"},
                {"label": "Dietary Fiber", "value": "7.8 g"},
                {"label": "Healthy Fats", "value": "50.2 g"},
            ],
            "suggested_uses": ["Executive desk snacking", "Post-workout protein handful", "Gifting & entertaining"],
            "ingredients": "Whole Cashews (30%), Raw Almonds (30%), Kashmiri Walnuts (20%), Pistachios (20%).",
            "storage_instructions": "Store in an airtight glass jar in a cool place or refrigerate.",
            "origin": "Curated by Mr. K Nuts and Seeds",
            "badge": "₹1,400 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-mixed-nuts.png",
            "variants": _weight_variants("MRK-MXN", 1400, default_label="250g", stock_base=40),
        },

        # SEEDS (+ Mixed Nuts and Seeds ₹1,000/kg)
        {
            "category": "seeds",
            "name": "Mixed Nuts and Seeds",
            "slug": "mixed-nuts-and-seeds",
            "short_tagline": "Power blend of tree nuts, pumpkin, sunflower, flax & melon seeds • ₹1,000 / 1kg",
            "description": "An energizing daily pantry blend pairing crunchy almonds, cashews, and walnuts with protein-rich pumpkin, sunflower, watermelon, and flax seeds.",
            "health_benefits": [
                "Balanced synergy of Omega-3 seeds and Vitamin E-rich nuts",
                "High in zinc, magnesium, and plant-based dietary fiber",
                "Zero refined oils, salt, or sugar",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "565 kcal"},
                {"label": "Protein", "value": "22.8 g"},
                {"label": "Dietary Fiber", "value": "9.4 g"},
                {"label": "Zinc", "value": "5.6 mg"},
            ],
            "suggested_uses": ["Morning smoothie & oatmeal topping", "Salad crunch", "Mid-day energy jar"],
            "ingredients": "Almonds, Cashews, Walnuts, Pumpkin Seeds, Sunflower Seeds, Watermelon Seeds, Flax Seeds.",
            "storage_instructions": "Keep tightly sealed in a cool, dark pantry.",
            "origin": "Curated by Mr. K Nuts and Seeds",
            "badge": "₹1,000 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-mixed-nuts-seeds.png",
            "variants": _weight_variants("MRK-MNS", 1000, default_label="250g", stock_base=45),
        },
        {
            "category": "seeds",
            "name": "Pumpkin Seeds (AAA Green)",
            "slug": "pumpkin-seeds",
            "short_tagline": "Raw hulless green pepitas rich in zinc & magnesium • ₹900 / 1kg",
            "description": "Plump, stone-cleaned AAA green pumpkin seeds (pepitas) dried gently to retain their nutty crunch and vibrant emerald color.",
            "health_benefits": [
                "Excellent natural source of zinc and magnesium",
                "Rich in plant protein and heart-friendly unsaturated fats",
                "Supports everyday mineral nourishment",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "559 kcal"},
                {"label": "Protein", "value": "30.2 g"},
                {"label": "Magnesium", "value": "592 mg"},
                {"label": "Zinc", "value": "7.8 mg"},
            ],
            "suggested_uses": ["Salads & soup toppers", "Roasted lightly with sea salt", "Smoothie bowls & trail mixes"],
            "ingredients": "100% Raw Hulled Green Pumpkin Seeds.",
            "storage_instructions": "Store in a cool, dark airtight jar or refrigerate.",
            "origin": "India",
            "badge": "₹900 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-pumpkin-seeds.png",
            "variants": _weight_variants("MRK-PMP", 900, default_label="250g", stock_base=42),
        },
        {
            "category": "seeds",
            "name": "Sunflower Seeds",
            "slug": "sunflower-seeds",
            "short_tagline": "Crisp hulled sunflower kernels packed with Vitamin E • ₹400 / 1kg",
            "description": "Clean, uniform grey-white sunflower seed kernels gently dried for a mild nutty crunch across breakfasts, breads, and savory snacks.",
            "health_benefits": [
                "Abundant in Vitamin E and selenium antioxidants",
                "Good source of dietary fiber and B-vitamins",
                "Naturally cholesterol-free plant nutrition",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "584 kcal"},
                {"label": "Protein", "value": "20.8 g"},
                {"label": "Vitamin E", "value": "35.2 mg"},
                {"label": "Dietary Fiber", "value": "8.6 g"},
            ],
            "suggested_uses": ["Multigrain baking", "Granola & yogurt parfaits", "Dry-roasted spiced snack"],
            "ingredients": "100% Hulled Sunflower Seed Kernels.",
            "storage_instructions": "Keep sealed away from heat and moisture.",
            "origin": "Karnataka, India",
            "badge": "₹400 / kg",
            "is_featured": False,
            "image": "/images/prod-sunflower-seeds.png",
            "variants": _weight_variants("MRK-SUN", 400, default_label="250g", stock_base=55),
        },
        {
            "category": "seeds",
            "name": "Flax Seeds (Alsi)",
            "slug": "flax-seeds",
            "short_tagline": "Glossy brown flax seeds rich in plant Omega-3 & lignans • ₹350 / 1kg",
            "description": "Machine-cleaned whole brown flax seeds (Alsi) prized for their nutty toasted aroma when lightly dry-roasted or freshly ground.",
            "health_benefits": [
                "One of nature's richest sources of plant Omega-3 (ALA)",
                "High in soluble and insoluble dietary fiber",
                "Contains natural plant lignans",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "534 kcal"},
                {"label": "Dietary Fiber", "value": "27.3 g"},
                {"label": "Protein", "value": "18.3 g"},
                {"label": "Omega-3 (ALA)", "value": "22.8 g"},
            ],
            "suggested_uses": ["Lightly dry-roasted mukhwas", "Ground into smoothies & rotis", "Egg-free baking binder"],
            "ingredients": "100% Whole Clean Brown Flax Seeds.",
            "storage_instructions": "Store whole in an airtight container; refrigerate after grinding.",
            "origin": "Madhya Pradesh, India",
            "badge": "₹350 / kg",
            "is_featured": False,
            "image": "/images/prod-flax-seeds.png",
            "variants": _weight_variants("MRK-FLX", 350, default_label="250g", stock_base=60),
        },
        {
            "category": "seeds",
            "name": "Halim Seeds (Aliv / Garden Cress)",
            "slug": "halim-seeds",
            "short_tagline": "Traditional iron-rich reddish-brown aliv seeds • ₹350 / 1kg",
            "description": "Pure, clean Halim (Garden Cress / Aliv) seeds cherished in traditional Indian kitchens for warm winter laddoos, soaked milk drinks, and daily iron nourishment.",
            "health_benefits": [
                "Naturally rich source of iron and folate",
                "Provides plant protein, calcium, and dietary fiber",
                "Traditional kitchen staple for seasonal nourishment",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "454 kcal"},
                {"label": "Protein", "value": "25.3 g"},
                {"label": "Dietary Fiber", "value": "7.6 g"},
                {"label": "Iron", "value": "100 mg"},
            ],
            "suggested_uses": ["Soaked in warm milk or lemon water", "Traditional Aliv & coconut laddoos", "Porridge topping"],
            "ingredients": "100% Clean Whole Halim (Garden Cress) Seeds.",
            "storage_instructions": "Store in a dry, airtight jar away from humidity.",
            "origin": "Rajasthan, India",
            "badge": "₹350 / kg",
            "is_new_arrival": True,
            "image": "/images/prod-halim-seeds.png",
            "variants": _weight_variants("MRK-HAL", 350, default_label="250g", stock_base=48),
        },
        {
            "category": "seeds",
            "name": "Cucumber Seeds (Magaj / Kheera Beej)",
            "slug": "cucumber-seeds",
            "short_tagline": "Cooling, creamy hulled cucumber seed kernels • ₹800 / 1kg",
            "description": "Delicate ivory cucumber seed kernels (Magaj) gently hulled and cleaned. Adds subtle nutty creaminess to Indian gravies, thandai, and summer coolers.",
            "health_benefits": [
                "Naturally cooling seed rich in plant protein",
                "Provides potassium, phosphorus, and magnesium",
                "Light, easy-to-digest everyday pantry seed",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "542 kcal"},
                {"label": "Protein", "value": "24.0 g"},
                {"label": "Healthy Fats", "value": "42.0 g"},
                {"label": "Magnesium", "value": "310 mg"},
            ],
            "suggested_uses": ["Traditional thandai & sharbat", "Mughlai gravy thickener", "Dry-fruit energy bites"],
            "ingredients": "100% Hulled Cucumber Seed Kernels.",
            "storage_instructions": "Keep sealed in a cool, dry place or refrigerate.",
            "origin": "North India",
            "badge": "₹800 / kg",
            "is_featured": False,
            "image": "/images/prod-cucumber-seeds.png",
            "variants": _weight_variants("MRK-CUC", 800, default_label="250g", stock_base=36),
        },
        {
            "category": "seeds",
            "name": "Watermelon Seeds (Tarbooz Magaj)",
            "slug": "watermelon-seeds",
            "short_tagline": "Plump roasted-ready watermelon seed kernels • ₹1,000 / 1kg",
            "description": "Premium hulled watermelon seed kernels (Tarbooz Magaj) sorted for clean ivory tone and crisp bite. Packed with protein, magnesium, and B-vitamins.",
            "health_benefits": [
                "High plant-based protein content (~28g per 100g)",
                "Rich in magnesium, iron, and zinc",
                "Versatile low-carb crunch for salads & mithai",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "557 kcal"},
                {"label": "Protein", "value": "28.3 g"},
                {"label": "Magnesium", "value": "515 mg"},
                {"label": "Iron", "value": "7.3 mg"},
            ],
            "suggested_uses": ["Festive barfi & halwa garnish", "Lightly roasted trail mix", "Smoothies & seed butters"],
            "ingredients": "100% Hulled Watermelon Seed Kernels.",
            "storage_instructions": "Store in an airtight jar in a cool cabinet.",
            "origin": "Rajasthan, India",
            "badge": "₹1,000 / kg",
            "is_featured": True,
            "image": "/images/prod-watermelon-seeds.png",
            "variants": _weight_variants("MRK-WTM", 1000, default_label="250g", stock_base=38),
        },

        # RAISINS
        {
            "category": "raisins",
            "name": "Black Raisins (Black Kishmish)",
            "slug": "black-kishmish",
            "short_tagline": "Juicy seedless sun-dried black raisins • ₹750 / 1kg",
            "description": "Plump seedless black grapes dried naturally under warm vineyard sun without sulphur dioxide. Deep, jammy sweetness perfect for daily wellness rituals.",
            "health_benefits": [
                "Natural source of dietary iron and potassium",
                "Contains resveratrol and natural grape polyphenols",
                "Zero added sugar or sulphur preservatives",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "299 kcal"},
                {"label": "Natural Sugars", "value": "59.2 g"},
                {"label": "Dietary Fiber", "value": "3.7 g"},
                {"label": "Iron", "value": "1.9 mg"},
                {"label": "Potassium", "value": "749 mg"},
            ],
            "suggested_uses": ["Overnight soaked raisin water", "Morning porridge & cereal", "Trail mixes & baking"],
            "ingredients": "100% Sun-Dried Seedless Black Grapes.",
            "storage_instructions": "Keep sealed in a cool, dry place away from humidity.",
            "origin": "Sangli & Nashik, India",
            "badge": "₹750 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-black-kishmish.png",
            "variants": _weight_variants("MRK-BKM", 750, default_label="250g", stock_base=60),
        },
        {
            "category": "raisins",
            "name": "Yellow Raisins (Yellow Kishmish)",
            "slug": "yellow-kishmish",
            "short_tagline": "Elongated golden raisins with honeyed tang • ₹700 / 1kg",
            "description": "Long, plump golden raisins prized for their delicate honeyed taste and soft chew. Hand-cleaned and stemless for effortless cooking and snacking.",
            "health_benefits": [
                "Quick natural carbohydrate energy for active days",
                "Provides potassium and soluble dietary fiber",
                "Naturally fat-free and cholesterol-free",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "302 kcal"},
                {"label": "Carbohydrates", "value": "79.5 g"},
                {"label": "Dietary Fiber", "value": "4.0 g"},
                {"label": "Potassium", "value": "744 mg"},
            ],
            "suggested_uses": ["Biryani, pulao & kheer", "Muffins & scones", "Kids lunchbox mixes"],
            "ingredients": "100% Sun-Dried Long Golden Raisins.",
            "storage_instructions": "Store in an airtight container in a cool, dry cabinet.",
            "origin": "Nashik, Maharashtra",
            "badge": "₹700 / kg",
            "is_featured": True,
            "image": "/images/prod-yellow-kishmish.png",
            "variants": _weight_variants("MRK-YKM", 700, default_label="250g", stock_base=52),
        },

        # DRY FRUITS
        {
            "category": "dry-fruits",
            "name": "Dry Fig (Afghani Anjeer)",
            "slug": "dry-fig",
            "short_tagline": "Soft mountain-dried anjeer garlands • ₹1,400 / 1kg",
            "description": "Naturally sweet Afghani dry figs gently sun-cured on clean mats. Soft golden-tan rings packed with gentle soluble fiber and earthy sweetness.",
            "health_benefits": [
                "Exceptional source of prebiotic dietary fiber",
                "Rich in plant-derived calcium, potassium & magnesium",
                "Naturally sweetened with zero refined sugar",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "249 kcal"},
                {"label": "Dietary Fiber", "value": "9.8 g"},
                {"label": "Calcium", "value": "162 mg"},
                {"label": "Potassium", "value": "680 mg"},
            ],
            "suggested_uses": ["Soak 2 figs overnight for breakfast", "Anjeer badam milkshake", "Artisan cheese boards"],
            "ingredients": "100% Sun-Dried Mountain Figs (Ficus carica).",
            "storage_instructions": "Store in an airtight glass jar in a cool place or refrigerator.",
            "origin": "Herat, Afghanistan",
            "badge": "₹1,400 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-dry-fig.png",
            "variants": _weight_variants("MRK-FIG", 1400, default_label="250g", stock_base=36),
        },
        {
            "category": "dry-fruits",
            "name": "Dry Mixed Fruits",
            "slug": "dry-mixed-fruits",
            "short_tagline": "Vibrant medley of dried kiwi, pineapple, berries, figs & tropical fruits • ₹800 / 1kg",
            "description": "Colorful fruit-forward assortment bringing together dehydrated kiwi rings, golden pineapple, berries, papaya, coconut cubes, banana chips, and sweet figs.",
            "health_benefits": [
                "Rich in natural fruit fiber, potassium, and antioxidants",
                "Fat-free fruity chew for desserts, baking & snacking",
                "Bright natural fruit flavors the whole family enjoys",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "340 kcal"},
                {"label": "Dietary Fiber", "value": "7.2 g"},
                {"label": "Potassium", "value": "485 mg"},
                {"label": "Vitamin C", "value": "22 mg"},
            ],
            "suggested_uses": ["Fruit cakes & plum pudding", "Yogurt parfaits & cereals", "Festive grazing platters"],
            "ingredients": "Dehydrated Kiwi, Pineapple Rings, Berries, Dried Figs, Banana Chips, Papaya, Coconut Cubes.",
            "storage_instructions": "Store in an airtight jar in a cool, dry cabinet.",
            "origin": "Curated by Mr. K Nuts and Seeds",
            "badge": "₹800 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-dry-mixed-fruits.png",
            "variants": _weight_variants("MRK-DMF", 800, default_label="250g", stock_base=44),
        },
        {
            "category": "dry-fruits",
            "name": "Dry Amla (Dry Gooseberry)",
            "slug": "dry-gooseberry",
            "short_tagline": "Sun-dried Indian gooseberry slices • ₹600 / 1kg",
            "description": "Wild forest Indian gooseberries (Amla) sliced and gently sun-dried to preserve their bright tangy character and natural Vitamin C.",
            "health_benefits": [
                "Traditional source of natural Vitamin C and polyphenols",
                "Refreshing digestive post-meal bite",
                "Made without artificial colors or synthetic flavors",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "284 kcal"},
                {"label": "Dietary Fiber", "value": "14.2 g"},
                {"label": "Vitamin C", "value": "180 mg"},
                {"label": "Carbohydrates", "value": "66.0 g"},
            ],
            "suggested_uses": ["Post-meal mukhwas", "Travel snack", "Steeped in warm herbal water"],
            "ingredients": "Sun-Dried Indian Gooseberry (Amla) Slices.",
            "storage_instructions": "Keep sealed in a dry jar away from moisture.",
            "origin": "Pratapgarh, India",
            "badge": "₹600 / kg",
            "is_new_arrival": True,
            "image": "/images/prod-dry-amla.png",
            "variants": _weight_variants("MRK-AML", 600, default_label="250g", stock_base=45),
        },

        # HONEY & WELLNESS
        {
            "category": "honey-wellness",
            "name": "Himalaya Honey (Pure Wildflower)",
            "slug": "himalaya-honey",
            "short_tagline": "Raw unheated mountain multiflora honey • ₹450 / 1kg",
            "description": "Pure, unfiltered Himalayan wildflower honey collected from high-altitude floral valleys. Rich golden viscosity with delicate herbal floral notes and zero sugar adulteration.",
            "health_benefits": [
                "Unheated raw honey preserving natural pollen & enzymes",
                "Natural whole-food sweetener for teas, toast & warm water",
                "Zero added cane sugar, corn syrup, or preservatives",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "304 kcal"},
                {"label": "Natural Carbohydrates", "value": "82.4 g"},
                {"label": "Added Cane Sugar", "value": "0 g"},
            ],
            "suggested_uses": ["Morning warm water & lemon", "Drizzled over nuts & figs", "Herbal teas & breakfast bowls"],
            "ingredients": "100% Pure Raw Himalayan Multiflora Honey.",
            "storage_instructions": "Store tightly capped at room temperature; natural crystallization is a sign of purity.",
            "origin": "Himalayan Foothills, India",
            "badge": "₹450 / kg",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-himalaya-honey.png",
            "variants": _weight_variants("MRK-HNY", 450, default_label="1kg", stock_base=50),
        },
        {
            "category": "honey-wellness",
            "name": "Honey Amla (1 Whole Piece)",
            "slug": "honey-gooseberry",
            "short_tagline": "1 whole gooseberry steeped in pure wildflower honey • ₹15 / 1 whole piece",
            "description": "Whole Indian gooseberries slowly infused in pure wildflower honey—never refined sugar syrup. Priced at ₹15 per 1 whole piece, with convenient family multi-piece packs.",
            "health_benefits": [
                "Combines natural Vitamin C from whole Amla with raw honey enzymes",
                "Zero refined white sugar or glucose syrup",
                "Convenient 1 whole piece daily wellness serving",
            ],
            "nutritional_highlights": [
                {"label": "Serving", "value": "1 Whole Piece (~25g)"},
                {"label": "Energy (per piece)", "value": "78 kcal"},
                {"label": "Vitamin C", "value": "28 mg"},
            ],
            "suggested_uses": ["1 whole piece every morning", "Warm honey-amla infusion", "Natural sweet treat after meals"],
            "ingredients": "Whole Indian Gooseberry (Amla), Pure Wildflower Honey.",
            "storage_instructions": "Store tightly capped at room temperature away from direct heat.",
            "origin": "Nilgiri Foothills, India",
            "badge": "₹15 / 1 Whole Piece",
            "is_featured": True,
            "is_best_seller": True,
            "image": "/images/prod-honey-amla.png",
            "variants": [
                ("1 Whole Piece", 25, "MRK-HML-1PC", 15, 0, 9, 120, True),
                ("5 Whole Pieces", 125, "MRK-HML-5PC", 75, 0, 45, 60, False),
                ("10 Whole Pieces", 250, "MRK-HML-10PC", 150, 0, 90, 45, False),
                ("20 Whole Pieces", 500, "MRK-HML-20PC", 300, 0, 180, 30, False),
            ],
        },

        # DATES (Seasonal Price on Request — Do not mention price)
        {
            "category": "dates",
            "name": "Kimia Dates (Velvet Mazafati)",
            "slug": "kimia-dates",
            "short_tagline": "Melt-in-mouth dark chocolatey Iranian Kimia dates",
            "description": "Authentic Bam-region Kimia dates prized for their silky, caramel-soft flesh and naturally dark obsidian sheen. Harvested fresh and cold-stored for peak moisture.",
            "health_benefits": [
                "Rich in potassium, magnesium, and natural energy",
                "Whole-food natural sweetener rich in soluble fiber",
                "Zero added sugar, wax, or glucose glaze",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "277 kcal"},
                {"label": "Dietary Fiber", "value": "6.7 g"},
                {"label": "Potassium", "value": "696 mg"},
                {"label": "Magnesium", "value": "54 mg"},
            ],
            "suggested_uses": ["Stuffed with roasted almonds", "Pre-workout natural boost", "Date smoothies & shakes"],
            "ingredients": "100% Fresh Soft Kimia (Mazafati) Dates.",
            "storage_instructions": "Refrigerate at 2–6°C in sealed box to keep moist and velvety.",
            "origin": "Bam, Iran",
            "badge": "Bam Origin",
            "is_featured": True,
            "is_price_on_request": True,
            "image": "/images/prod-kimia-dates.png",
            "variants": _enquiry_variants("MRK-KIM", default_label="500g", stock_base=50),
        },
        {
            "category": "dates",
            "name": "Safawi Dates (Madinah Reserve)",
            "slug": "safawi-dates",
            "short_tagline": "Deep mahogany Saudi dates with gentle molasses notes",
            "description": "Cultivated in the fertile oases of Al-Madinah, Safawi dates feature a dark glossy skin, firm yet tender bite, and balanced sweetness without stickiness.",
            "health_benefits": [
                "Rich in dietary fiber and essential trace minerals",
                "Source of iron, potassium, and B-vitamins",
                "Naturally wholesome whole-fruit sweetness",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "282 kcal"},
                {"label": "Dietary Fiber", "value": "7.5 g"},
                {"label": "Potassium", "value": "656 mg"},
                {"label": "Iron", "value": "1.1 mg"},
            ],
            "suggested_uses": ["Pair with coffee or kahwa", "Daily morning nutrition", "Festive gifting platters"],
            "ingredients": "100% Whole Madinah Safawi Dates.",
            "storage_instructions": "Store in an airtight container in a cool, dry place or refrigerate.",
            "origin": "Al-Madinah, Saudi Arabia",
            "badge": "Madinah Origin",
            "is_price_on_request": True,
            "image": "/images/prod-safawi-dates.png",
            "variants": _enquiry_variants("MRK-SAF", default_label="500g", stock_base=36),
        },
        {
            "category": "dates",
            "name": "Medjool Dates (Royal Jumbo)",
            "slug": "medjool-dates",
            "short_tagline": "Extra-large caramel-toffee gourmet royal Medjool dates",
            "description": "Hand-picked Royal Jumbo Medjool dates celebrating rich toffee and wildflower-caramel flavor. Meaty, succulent, and impressive on luxury grazing boards.",
            "health_benefits": [
                "High in potassium—more per gram than bananas",
                "Contains copper, magnesium, and antioxidants",
                "Ideal whole-food swap for refined baking sugars",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "277 kcal"},
                {"label": "Dietary Fiber", "value": "6.7 g"},
                {"label": "Potassium", "value": "696 mg"},
                {"label": "Copper", "value": "0.36 mg"},
            ],
            "suggested_uses": ["Walnut & tahini stuffed dates", "Caramel date energy balls", "Luxury dessert platters"],
            "ingredients": "100% Jumbo Royal Medjool Dates.",
            "storage_instructions": "Keep sealed in refrigerator or cool pantry away from sunlight.",
            "origin": "Jordan Valley",
            "badge": "Royal Jumbo",
            "is_featured": True,
            "is_new_arrival": True,
            "is_price_on_request": True,
            "image": "/images/prod-medjool-dates.png",
            "variants": _enquiry_variants("MRK-MED", default_label="500g", stock_base=28),
        },
        {
            "category": "dates",
            "name": "Maryam Dates (Piarom Reserve)",
            "slug": "maryam-dates",
            "short_tagline": "Aromatic dark semi-dry Maryam dates with nutty toffee character",
            "description": "Sought-after thin-skinned Maryam (Piarom) dates prized for their long slender silhouette, lower moisture, and refined butterscotch-caramel depth.",
            "health_benefits": [
                "Concentrated natural minerals including potassium and magnesium",
                "High in dietary fiber with a clean, non-sticky finish",
                "Zero added sugar, syrup, or preservatives",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "284 kcal"},
                {"label": "Dietary Fiber", "value": "7.8 g"},
                {"label": "Potassium", "value": "675 mg"},
                {"label": "Magnesium", "value": "52 mg"},
            ],
            "suggested_uses": ["Tea & coffee accompaniment", "Nut-stuffed gifting", "Daily post-meal sweet bite"],
            "ingredients": "100% Whole Sun-Cured Maryam (Piarom) Dates.",
            "storage_instructions": "Store in a cool, dry airtight jar.",
            "origin": "Hajiabad Foothills",
            "badge": "Maryam Reserve",
            "is_featured": True,
            "is_new_arrival": True,
            "is_price_on_request": True,
            "image": "/images/prod-safawi-dates.png",
            "variants": _enquiry_variants("MRK-MRY", default_label="500g", stock_base=34),
        },
        {
            "category": "dates",
            "name": "Ajwa Dates (Al-Madinah Heritage)",
            "slug": "ajwa-dates",
            "short_tagline": "Celebrated dark-ebony soft Madinah Ajwa dates with delicate prune notes",
            "description": "Authentic Al-Madinah Ajwa dates cherished for their rich dark hue, gentle fine-wrinkled skin, and subtly sweet, velvety flesh with delicate floral undertones.",
            "health_benefits": [
                "Rich in natural polyphenols, potassium, and iron",
                "Wholesome source of soluble dietary fiber and antioxidants",
                "Pure whole fruit with zero glaze or artificial sweetness",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "282 kcal"},
                {"label": "Dietary Fiber", "value": "7.6 g"},
                {"label": "Potassium", "value": "690 mg"},
                {"label": "Iron", "value": "1.3 mg"},
            ],
            "suggested_uses": ["Traditional morning 3-date ritual", "Festive & wellness gifting", "Soaked milk blends"],
            "ingredients": "100% Authentic Al-Madinah Ajwa Dates.",
            "storage_instructions": "Store sealed in a cool place or refrigerate for lasting softness.",
            "origin": "Al-Madinah, Saudi Arabia",
            "badge": "Madinah Ajwa",
            "is_featured": True,
            "is_price_on_request": True,
            "image": "/images/prod-black-semidry-dates.png",
            "variants": _enquiry_variants("MRK-AJW", default_label="500g", stock_base=30),
        },
        {
            "category": "dates",
            "name": "Local Seedless Dates",
            "slug": "local-seedless-dates",
            "short_tagline": "Convenient pitted sun-cured dates ready for snacking & blending",
            "description": "Cleaned and pitted local harvest dates offering hassle-free convenience for busy mornings, homemade energy bars, chutneys, and smoothies.",
            "health_benefits": [
                "100% natural fruit with zero added syrup",
                "Rich in insoluble & soluble dietary fiber",
                "Convenient pit-free format for cooking and kids",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "280 kcal"},
                {"label": "Dietary Fiber", "value": "7.1 g"},
                {"label": "Iron", "value": "1.0 mg"},
                {"label": "Potassium", "value": "640 mg"},
            ],
            "suggested_uses": ["Date & tamarind chutney", "Oat & nut energy bars", "Daily baking sweetener"],
            "ingredients": "100% Pitted Sun-Cured Seedless Dates.",
            "storage_instructions": "Store in an airtight container in a cool, dry place.",
            "origin": "Kutch, Gujarat",
            "badge": "Seedless",
            "is_price_on_request": True,
            "image": "/images/prod-seedless-dates.png",
            "variants": _enquiry_variants("MRK-LSD", default_label="500g", stock_base=50),
        },
        {
            "category": "dates",
            "name": "Black Semi-Dry Dates",
            "slug": "black-semi-dry-dates",
            "short_tagline": "Chewy obsidian semi-dry dates with deep roasted-sugar depth",
            "description": "Firm, semi-dry black dates cured naturally on the palm to lock in concentrated caramel notes and long shelf stability without refrigeration.",
            "health_benefits": [
                "Slow-release natural carbohydrates and fiber",
                "Rich in potassium, calcium, and phenolic antioxidants",
                "Long natural shelf life without preservatives",
            ],
            "nutritional_highlights": [
                {"label": "Energy (per 100g)", "value": "288 kcal"},
                {"label": "Dietary Fiber", "value": "8.0 g"},
                {"label": "Potassium", "value": "685 mg"},
                {"label": "Calcium", "value": "64 mg"},
            ],
            "suggested_uses": ["Warm spiced date milk", "Long travel snack", "Traditional winter laddoos"],
            "ingredients": "100% Whole Black Semi-Dry Dates.",
            "storage_instructions": "Store in a cool, dry airtight container.",
            "origin": "Southern Oasis Farms",
            "badge": "Semi-Dry",
            "is_new_arrival": True,
            "is_price_on_request": True,
            "image": "/images/prod-black-semidry-dates.png",
            "variants": _enquiry_variants("MRK-BSD", default_label="500g", stock_base=42),
        },

        # GIFT BOXES
        {
            "category": "gift-boxes",
            "name": "Royal Heritage Dry Fruit Gift Box",
            "slug": "royal-heritage-gift-box",
            "short_tagline": "Gold-embossed keepsake box with Cashew, Badam, Salted Pista & Walnuts",
            "description": "Designed for auspicious celebrations, weddings, and executive gifting. Houses airtight jars of Cashew (W240), Badam, Salted Roasted Pista, and Kashmiri Walnuts.",
            "health_benefits": [
                "100% pure whole dry fruits—zero artificial sweets or fillers",
                "Reusable luxury rigid botanical keepsake box",
                "Personalized greeting card option via order notes",
            ],
            "nutritional_highlights": [
                {"label": "Assortment", "value": "4 Signature Varieties"},
                {"label": "Shelf Life", "value": "6 Months"},
                {"label": "Packaging", "value": "Food-Grade Airtight Jars"},
            ],
            "suggested_uses": ["Festive gifting", "Corporate hampers", "Wedding return favors"],
            "ingredients": "Whole Cashews, Badam Almonds, Salted Roasted Pistachios, Kashmiri Walnuts.",
            "storage_instructions": "Store box in a cool, dry place away from direct heat.",
            "origin": "Curated in Bengaluru, India",
            "badge": "Luxury Gift",
            "is_featured": True,
            "is_best_seller": True,
            "is_gift_box": True,
            "image": "/images/prod-gift-box.png",
            "variants": [
                ("500g Assorted", 500, "MRK-GFT-500", 950, 0, 620, 24, False),
                ("1kg Grand Box", 1000, "MRK-GFT-1KG", 1800, 0, 1180, 18, True),
            ],
        },
    ]

    for idx, pdata in enumerate(products_data):
        cat = cat_map[pdata["category"]]
        prod = Product(
            category_id=cat.id,
            name=pdata["name"],
            slug=pdata["slug"],
            short_tagline=pdata["short_tagline"],
            description=pdata["description"],
            health_benefits=pdata["health_benefits"],
            nutritional_highlights=pdata["nutritional_highlights"],
            serving_size="30g (approx. 1 handful)",
            suggested_uses=pdata["suggested_uses"],
            ingredients=pdata["ingredients"],
            storage_instructions=pdata["storage_instructions"],
            origin=pdata["origin"],
            badge=pdata["badge"],
            is_featured=pdata.get("is_featured", False),
            is_best_seller=pdata.get("is_best_seller", False),
            is_new_arrival=pdata.get("is_new_arrival", False),
            is_gift_box=pdata.get("is_gift_box", False),
            is_price_on_request=pdata.get("is_price_on_request", False),
            is_active=True,
            display_order=idx + 1,
        )
        db.add(prod)
        db.flush()

        db.add(
            ProductImage(
                product_id=prod.id,
                image_url=pdata["image"],
                alt_text=pdata["name"],
                is_primary=True,
                sort_order=0,
            )
        )

        for v_tuple in pdata["variants"]:
            w_label, w_grams, sku, price, disc, cost, stock, is_def = v_tuple
            v = ProductVariant(
                product_id=prod.id,
                weight_label=w_label,
                weight_grams=w_grams,
                sku=sku,
                price=Decimal(str(price)),
                discount_percent=Decimal(str(disc)),
                cost_price=Decimal(str(cost)),
                stock_quantity=stock,
                low_stock_threshold=10,
                is_default=is_def,
                is_active=True,
            )
            db.add(v)
            db.flush()
            db.add(
                StockMovement(
                    product_id=prod.id,
                    variant_id=v.id,
                    admin_user_id=admin.id,
                    movement_type="initial",
                    quantity_change=stock,
                    previous_quantity=0,
                    new_quantity=stock,
                    reason="Initial harvest inventory",
                )
            )

    # 5. Banners
    db.add_all(
        [
            Banner(
                title="Hand-Picked Orchards. Pure Unadulterated Harvest.",
                subtitle="Single-origin nuts, superfood seeds, sun-dried kishmish, Himalaya honey, and royal dates—available in 100g, 250g, 500g & 1kg packs.",
                cta_text="Explore Collection",
                cta_link="/shop",
                image_url="/images/hero-luxury-nuts.png",
                badge_text="MR. K HARVEST RESERVE",
                position="hero",
                is_active=True,
                sort_order=1,
            ),
            Banner(
                title="Royal Heritage Gift Hampers",
                subtitle="Thoughtfully curated dry fruit & date keepsake boxes for weddings, festivals, and mindful corporate gifting.",
                cta_text="Shop Gift Boxes",
                cta_link="/gift-boxes",
                image_url="/images/prod-gift-box.png",
                badge_text="BESPOKE GIFTING",
                position="promo",
                is_active=True,
                sort_order=2,
            ),
        ]
    )

    # 6. Coupons
    db.add_all(
        [
            Coupon(
                code="PURE10",
                description="10% off on orders above ₹999",
                discount_type="percentage",
                discount_value=Decimal("10"),
                min_order_amount=Decimal("999"),
                max_discount_amount=Decimal("400"),
                is_active=True,
            ),
            Coupon(
                code="WELCOME15",
                description="15% off first harvest box above ₹1,499",
                discount_type="percentage",
                discount_value=Decimal("15"),
                min_order_amount=Decimal("1499"),
                max_discount_amount=Decimal("500"),
                is_active=True,
            ),
            Coupon(
                code="FESTIVE150",
                description="Flat ₹150 off on orders above ₹1,999",
                discount_type="fixed",
                discount_value=Decimal("150"),
                min_order_amount=Decimal("1999"),
                is_active=True,
            ),
        ]
    )

    # 7. Storefront Testimonials
    db.add_all(
        [
            Testimonial(
                customer_name="Meera Krishnan",
                location="Bengaluru",
                rating=5,
                quote="The Kimia dates and W240 cashews from Mr. K Nuts and Seeds taste genuinely farm-fresh. Being able to pick 100g, 250g, 500g, or 1kg packs is super convenient.",
                product_bought="Kimia Dates & Cashew",
                is_featured=True,
            ),
            Testimonial(
                customer_name="Vikramaditya Nair",
                location="Mumbai",
                rating=5,
                quote="Ordered Salted Roasted Pista, Pumpkin Seeds, and Himalaya Honey—everything arrived crisp, pure, and accurately weighed.",
                product_bought="Salted Pista & Himalaya Honey",
                is_featured=True,
            ),
            Testimonial(
                customer_name="Dr. Farah Siddiqui",
                location="Hyderabad",
                rating=5,
                quote="Love the Honey Amla whole pieces and sulphur-free Black Kishmish. Clean ingredients with transparent nutritional info.",
                product_bought="Honey Amla & Black Kishmish",
                is_featured=True,
            ),
        ]
    )

    db.commit()
