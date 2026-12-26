import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  Check,
  Copy,
  Gift,
  Leaf,
  MessageCircle,
  ShieldCheck,
  Sparkles,
  Star,
  Truck,
} from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";
import ProductCard from "../components/ProductCard";
import "./HomePage.css";

export default function HomePage() {
  const { settings, categories, banners, testimonials, offers, showToast } = useStore();
  const [allProducts, setAllProducts] = useState([]);
  const [activeHomeCat, setActiveHomeCat] = useState("all");
  const [bestSellers, setBestSellers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [copiedCode, setCopiedCode] = useState("");

  const fetchProducts = () => {
    setLoading(true);
    setLoadError("");
    Promise.all([
      publicApi.getProducts(),
      publicApi.getProducts({ best_seller: true }),
    ])
      .then(([all, best]) => {
        if (!Array.isArray(all)) {
          throw new Error("Unexpected response from /api/public/products");
        }
        setAllProducts(all);
        setBestSellers(Array.isArray(best) ? best.slice(0, 4) : []);
      })
      .catch((err) => {
        setLoadError(
          err.response?.data?.detail ||
            err.message ||
            "Unable to load products from the backend API."
        );
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchProducts();
  }, []);

  const visibleHomeProducts =
    activeHomeCat === "all"
      ? allProducts
      : allProducts.filter((p) => p.category_slug === activeHomeCat);

  const heroBanner = banners.find((b) => b.position === "hero") || {
    title: "Hand-Picked Orchards. Pure Unadulterated Harvest.",
    subtitle:
      "Single-origin nuts, sun-dried kishmish, and royal Madinah & Bam dates—graded fresh daily and packed in airtight botanical jars.",
    cta_text: "Explore Collection",
    cta_link: "/shop",
    image_url: "/images/hero-luxury-nuts.png",
    badge_text: "HARVEST RESERVE 2026",
  };

  const promoBanner = banners.find((b) => b.position === "promo");
  const waNum = (settings.whatsapp_number || "").replace(/\D/g, "");

  const handleCopyCoupon = (code) => {
    navigator.clipboard?.writeText(code);
    setCopiedCode(code);
    showToast(`Copied coupon code ${code}`);
    setTimeout(() => setCopiedCode(""), 2200);
  };

  return (
    <div className="page-transition">
      {/* Hero Section */}
      <section className="hero-section">
        <div className="container hero-grid">
          <div className="hero-copy">
            <span className="hero-badge">
              <Sparkles size={13} /> {heroBanner.badge_text || "PURE BOTANICAL HARVEST"}
            </span>
            <h1 className="hero-title serif">{heroBanner.title}</h1>
            <p className="hero-subtitle">{heroBanner.subtitle}</p>
            <div className="hero-actions">
              <Link to={heroBanner.cta_link || "/shop"} className="btn btn-primary">
                {heroBanner.cta_text || "Explore Collection"} <ArrowRight size={16} />
              </Link>
              <Link to="/custom-mix" className="btn btn-outline">
                Craft Custom Mix
              </Link>
            </div>
            <div className="hero-trust-strip">
              <div><ShieldCheck size={16} /> Unbleached &amp; Sulphur-Free</div>
              <div><Leaf size={16} /> Farm-Graded Fresh Batches</div>
              <div><Truck size={16} /> Free Delivery &gt; ₹{settings.free_delivery_threshold}</div>
            </div>
          </div>

          <div className="hero-visual">
            <div className="hero-frame">
              <img
                src={heroBanner.image_url || "/images/hero-luxury-nuts.png"}
                alt="Mr. K Nuts and Seeds luxury collection"
              />
              <div className="hero-floating-card">
                <span className="serif">{settings.brand_name}</span>
                <small>{settings.tagline}</small>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Shop by Category */}
      <section className="home-section">
        <div className="container">
          <div className="section-head">
            <span className="section-eyebrow">Curated Pantry</span>
            <h2 className="section-title">Shop by Category</h2>
            <p className="section-subtitle">
              Single-origin nuts, naturally sweet raisins, orchard dry fruits, and heritage dates.
            </p>
          </div>
          <div className="category-grid">
            {categories.map((cat) => (
              <Link key={cat.id} to={`/shop?category=${cat.slug}`} className="category-card">
                <div className="category-img-wrap">
                  <img
                    src={cat.image_url || "/images/prod-cashew.png"}
                    alt={cat.name}
                    loading="lazy"
                  />
                </div>
                <div className="category-meta">
                  <h3 className="serif">{cat.name}</h3>
                  <span>{cat.product_count} Selections →</span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Complete Harvest Catalogue with Instant Category Tabs */}
      <section className="home-section section-ivory">
        <div className="container">
          <div className="section-head-split">
            <div>
              <span className="section-eyebrow">Hover or Tap Cards for Full Nutrition • 100g, 250g, 500g &amp; 1kg</span>
              <h2 className="section-title">Our Harvest Collection</h2>
            </div>
            <Link to="/shop" className="btn btn-outline btn-sm">
              Filter &amp; Search All <ArrowRight size={15} />
            </Link>
          </div>
          <div className="category-pills-bar" style={{ marginBottom: "1.5rem" }}>
            <button
              type="button"
              className={`cat-pill ${activeHomeCat === "all" ? "active" : ""}`}
              onClick={() => setActiveHomeCat("all")}
            >
              All ({allProducts.length})
            </button>
            {categories.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`cat-pill ${activeHomeCat === c.slug ? "active" : ""}`}
                onClick={() => setActiveHomeCat(c.slug)}
              >
                {c.name}
              </button>
            ))}
          </div>
          {loading ? (
            <div className="products-grid">
              {Array.from({ length: 8 }).map((_, i) => (
                <div key={i} className="skeleton-card" />
              ))}
            </div>
          ) : loadError ? (
            <div className="shop-empty">
              <h3 className="serif">Could not connect to product catalogue</h3>
              <p>{loadError}</p>
              <button type="button" className="btn btn-primary btn-sm" onClick={fetchProducts}>
                Retry Loading Products
              </button>
            </div>
          ) : (
            <div className="products-grid">
              {visibleHomeProducts.map((prod) => (
                <ProductCard key={prod.id} product={prod} />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Special Offers & Gift Banner */}
      <section className="offers-band">
        <div className="container offers-grid">
          <div className="offers-copy">
            <span className="section-eyebrow" style={{ color: "var(--gold-400)" }}>
              Seasonal Privileges
            </span>
            <h2 className="serif" style={{ color: "#fffdf9", fontSize: "2.35rem", margin: "0 0 0.75rem" }}>
              {promoBanner ? promoBanner.title : "Exclusive Savings & Festive Gift Boxes"}
            </h2>
            <p style={{ color: "#dcd3c1", margin: "0 0 1.4rem" }}>
              {promoBanner
                ? promoBanner.subtitle
                : "Apply a privilege code in your cart or curate a bespoke dry-fruit gift box for loved ones."}
            </p>
            <div className="coupon-pills-grid">
              {offers.map((offer) => (
                <button
                  key={offer.code}
                  type="button"
                  className="coupon-chip"
                  onClick={() => handleCopyCoupon(offer.code)}
                >
                  <div>
                    <strong>{offer.code}</strong>
                    <small>{offer.description}</small>
                  </div>
                  {copiedCode === offer.code ? <Check size={16} /> : <Copy size={16} />}
                </button>
              ))}
            </div>
          </div>

          <div className="offers-gift-card">
            <img src="/images/prod-gift-box.png" alt="Royal Heritage Gift Box" />
            <div className="offers-gift-overlay">
              <Gift size={20} />
              <div>
                <strong className="serif">Royal Heritage Gift Boxes</strong>
                <p>Gold-embossed keepsake hampers ready to ship.</p>
              </div>
              <Link to="/gift-boxes" className="btn btn-gold btn-sm">
                Explore Hampers
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Best Sellers */}
      <section className="home-section">
        <div className="container">
          <div className="section-head-split">
            <div>
              <span className="section-eyebrow">Most Loved by Patrons</span>
              <h2 className="section-title">Best Sellers</h2>
            </div>
            <Link to="/shop?filter=best_seller" className="btn btn-outline btn-sm">
              Shop Best Sellers <ArrowRight size={15} />
            </Link>
          </div>
          <div className="products-grid">
            {bestSellers.map((prod) => (
              <ProductCard key={prod.id} product={prod} />
            ))}
          </div>
        </div>
      </section>

      {/* Product Health Highlights */}
      <section className="home-section section-sage">
        <div className="container">
          <div className="section-head">
            <span className="section-eyebrow">Honest Nutrition</span>
            <h2 className="section-title">Why Pure Harvest Matters</h2>
            <p className="section-subtitle">
              Every pack carries verified nutritional transparency—never bleached, oiled, or glazed.
            </p>
          </div>
          <div className="pillars-grid">
            <div className="pillar-card">
              <div className="pillar-icon"><Leaf size={22} /></div>
              <h3 className="serif">Zero Sulphur &amp; Artificial Polish</h3>
              <p>Our raisins and figs are sun-cured naturally without chemical bleaching agents, retaining rich natural fiber and trace minerals.</p>
            </div>
            <div className="pillar-card">
              <div className="pillar-icon"><Award size={22} /></div>
              <h3 className="serif">Whole-Food Micronutrients</h3>
              <p>From Vitamin E in raw Badam to plant Omega-3 in Kashmiri Walnuts and Potassium in Kimia Dates—everyday nutrition in its purest form.</p>
            </div>
            <div className="pillar-card">
              <div className="pillar-icon"><ShieldCheck size={22} /></div>
              <h3 className="serif">No Refined Sugar Infusions</h3>
              <p>Our Honey Gooseberry uses raw wildflower forest honey instead of glucose syrup, honoring traditional pantry craftsmanship.</p>
            </div>
            <div className="pillar-card">
              <div className="pillar-icon"><Sparkles size={22} /></div>
              <h3 className="serif">Small-Batch Cold Storage</h3>
              <p>Delicate dates and nuts stay in temperature-controlled storage until dispatched, sealing in fresh orchard crunch and aroma.</p>
            </div>
          </div>
        </div>
      </section>

      {/* About the Brand */}
      <section className="home-section">
        <div className="container about-split">
          <div className="about-photo">
            <img src="/images/prod-dry-fig.png" alt="Mr. K Nuts and Seeds heritage sourcing" />
          </div>
          <div className="about-text">
            <span className="section-eyebrow">Our Heritage</span>
            <h2 className="section-title">Pure Goodness. Naturally Better.</h2>
            <p>
              Born from a reverence for unhurried harvests, <strong>{settings.brand_name}</strong> partners
              directly with coastal Konkan cashew growers, Kashmiri walnut orchards, Sangli vineyards,
              and oasis date farms across Madinah, Bam, and the Jordan Valley.
            </p>
            <p>
              Every batch is hand-graded for size, moisture, and crispness—giving your family
              clean, honest whole foods you can inspect right on the label.
            </p>
            <div className="about-cta-row">
              <Link to="/about" className="btn btn-primary">Read Our Story</Link>
              <Link to="/custom-mix" className="btn btn-ghost">Build Your Own Mix</Link>
            </div>
          </div>
        </div>
      </section>

      {/* Customer Testimonials */}
      <section className="home-section section-ivory">
        <div className="container">
          <div className="section-head">
            <span className="section-eyebrow">Voices of Trust</span>
            <h2 className="section-title">What Our Customers Say</h2>
          </div>
          <div className="testimonials-grid">
            {testimonials.map((t) => (
              <blockquote key={t.id} className="testimonial-card">
                <div className="stars-row">
                  {Array.from({ length: t.rating }).map((_, idx) => (
                    <Star key={idx} size={15} fill="var(--gold-500)" color="var(--gold-500)" />
                  ))}
                </div>
                <p className="testimonial-quote">“{t.quote}”</p>
                <footer>
                  <strong>{t.customer_name}</strong>
                  <span>{t.location}{t.product_bought ? ` • ${t.product_bought}` : ""}</span>
                </footer>
              </blockquote>
            ))}
          </div>
        </div>
      </section>

      {/* WhatsApp Concierge CTA */}
      <section className="home-section">
        <div className="container concierge-box">
          <div>
            <span className="section-eyebrow">Personal Pantry Concierge</span>
            <h2 className="serif" style={{ margin: "0 0 0.4rem", fontSize: "2rem", color: "var(--forest-900)" }}>
              Need bulk gifting or help picking the right dates &amp; nuts?
            </h2>
            <p style={{ margin: 0, color: "var(--ink-500)" }}>
              Message our team directly on WhatsApp or visit our contact page for corporate &amp; wedding hampers.
            </p>
          </div>
          <div className="concierge-btns">
            <a
              href={`https://wa.me/${waNum}?text=${encodeURIComponent("Hello Mr. K Nuts and Seeds! I would like help choosing products.")}`}
              target="_blank"
              rel="noreferrer"
              className="btn btn-whatsapp"
            >
              <MessageCircle size={18} /> WhatsApp Us
            </a>
            <Link to="/contact" className="btn btn-outline">
              Contact Page
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
