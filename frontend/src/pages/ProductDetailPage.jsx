import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CheckCircle2,
  Heart,
  Leaf,
  Package,
  ShoppingBag,
  Sparkles,
  Star,
} from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";
import "./ProductDetailPage.css";

export default function ProductDetailPage() {
  const { slug } = useParams();
  const { addToCart, wishlistIds, toggleWishlist, formatPrice, showToast, settings } = useStore();
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedVariantId, setSelectedVariantId] = useState(null);
  const [activeImage, setActiveImage] = useState("");
  const [qty, setQty] = useState(1);

  const [reviewForm, setReviewForm] = useState({ customer_name: "", rating: 5, title: "", comment: "" });
  const [submittingReview, setSubmittingReview] = useState(false);

  const loadProduct = () => {
    setLoading(true);
    publicApi
      .getProduct(slug)
      .then((data) => {
        setProduct(data);
        const def = data.variants?.find((v) => v.is_default) || data.variants?.[0];
        setSelectedVariantId(def?.id);
        setActiveImage(data.primary_image || data.images?.[0]?.image_url || "/images/prod-cashew.png");
      })
      .catch(() => setProduct(null))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadProduct();
  }, [slug]);

  if (loading) return <div className="container pdetail-loading">Loading product details...</div>;
  if (!product) {
    return (
      <div className="container pdetail-loading">
        <h2 className="serif">Product not found</h2>
        <Link to="/shop" className="btn btn-primary btn-sm">Back to Shop</Link>
      </div>
    );
  }

  const activeVariant = product.variants?.find((v) => v.id === selectedVariantId) || product.variants?.[0];
  const isWishlisted = wishlistIds.includes(product.id);
  const inStock = activeVariant && activeVariant.stock_quantity > 0;
  const isEnquiryOnly = !!product.is_price_on_request;
  const waNum = (settings?.whatsapp_number || "919876543210").replace(/\D/g, "");
  const waEnquiryUrl = `https://wa.me/${waNum}?text=${encodeURIComponent(
    `Hello ${settings?.brand_name || "Mr. K Nuts and Seeds"}, I would like to know the current price & order ${product.name} (${activeVariant?.weight_label || "250g"}).`
  )}`;

  const handleReviewSubmit = async (e) => {
    e.preventDefault();
    setSubmittingReview(true);
    try {
      await publicApi.submitReview(product.slug, reviewForm);
      showToast("Thank you! Your review has been published.");
      setReviewForm({ customer_name: "", rating: 5, title: "", comment: "" });
      loadProduct();
    } catch (err) {
      showToast(err.response?.data?.detail || "Could not submit review.", "error");
    } finally {
      setSubmittingReview(false);
    }
  };

  return (
    <div className="container pdetail-page page-transition">
      <Link to="/shop" className="back-link">
        <ArrowLeft size={16} /> Back to Catalogue
      </Link>

      <div className="pdetail-grid">
        {/* Gallery */}
        <div className="pdetail-gallery">
          <div className="pdetail-main-img">
            <img src={activeImage} alt={product.name} />
          </div>
          {product.images?.length > 1 && (
            <div className="pdetail-thumbs">
              {product.images.map((img) => (
                <button
                  key={img.id}
                  type="button"
                  className={`thumb-btn ${activeImage === img.image_url ? "active" : ""}`}
                  onClick={() => setActiveImage(img.image_url)}
                >
                  <img src={img.image_url} alt={img.alt_text || product.name} />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Purchase & Info */}
        <div className="pdetail-info">
          <div className="pdetail-badges">
            <span className="badge badge-gold">{product.category_name}</span>
            {product.badge && <span className="badge badge-forest">{product.badge}</span>}
            {product.origin && <span className="pdetail-origin">Origin: {product.origin}</span>}
          </div>

          <h1 className="serif pdetail-title">{product.name}</h1>
          <p className="pdetail-tagline">{product.short_tagline}</p>

          <div className="pdetail-rating-bar">
            <Star size={16} fill="var(--gold-500)" color="var(--gold-500)" />
            <strong>{product.avg_rating}</strong>
            <span>({product.review_count} customer reviews)</span>
          </div>

          <div className="pdetail-price-box">
            {isEnquiryOnly ? (
              <span className="pdetail-price" style={{ fontSize: "1.25rem", color: "var(--gold-600)" }}>
                Seasonal Harvest Rate — Enquire on WhatsApp
              </span>
            ) : (
              <>
                <span className="pdetail-price">{activeVariant ? formatPrice(activeVariant.final_price) : "—"}</span>
                {activeVariant?.discount_percent > 0 && (
                  <>
                    <span className="pdetail-mrp">{formatPrice(activeVariant.price)}</span>
                    <span className="badge badge-success">Save {Math.round(activeVariant.discount_percent)}%</span>
                  </>
                )}
              </>
            )}
          </div>

          <div className="pdetail-variants">
            <span className="form-label">Select Pack Weight</span>
            <div className="pdetail-var-list">
              {product.variants?.map((v) => (
                <button
                  key={v.id}
                  type="button"
                  className={`variant-pill ${v.id === activeVariant?.id ? "selected" : ""}`}
                  onClick={() => setSelectedVariantId(v.id)}
                >
                  {isEnquiryOnly ? v.weight_label : `${v.weight_label} — ${formatPrice(v.final_price)}`}
                </button>
              ))}
            </div>
            <small className="pdetail-stock-note">
              {inStock ? `${activeVariant.stock_quantity} packs available in fresh harvest stock` : "Currently sold out"}
            </small>
          </div>

          <div className="pdetail-actions">
            {isEnquiryOnly ? (
              <a
                href={waEnquiryUrl}
                target="_blank"
                rel="noreferrer"
                className="btn btn-whatsapp"
                style={{ flex: 1 }}
              >
                Enquire &amp; Order ({activeVariant?.weight_label}) on WhatsApp
              </a>
            ) : (
              <>
                <div className="qty-stepper pdetail-qty">
                  <button type="button" onClick={() => setQty((q) => Math.max(1, q - 1))}>-</button>
                  <span>{qty}</span>
                  <button
                    type="button"
                    onClick={() => setQty((q) => Math.min(activeVariant?.stock_quantity || 1, q + 1))}
                  >
                    +
                  </button>
                </div>
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: 1 }}
                  disabled={!inStock}
                  onClick={() => addToCart(product, activeVariant, qty)}
                >
                  <ShoppingBag size={17} /> {inStock ? "Add to Cart" : "Out of Stock"}
                </button>
              </>
            )}
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => toggleWishlist(product.id, product.name)}
            >
              <Heart size={18} fill={isWishlisted ? "#b43434" : "none"} color={isWishlisted ? "#b43434" : "currentColor"} />
            </button>
          </div>

          <div className="pdetail-section">
            <h3 className="serif">About This Harvest</h3>
            <p>{product.description}</p>
          </div>

          {product.health_benefits?.length > 0 && (
            <div className="pdetail-section">
              <h3 className="serif"><Leaf size={18} /> Wellness &amp; Health Highlights</h3>
              <ul className="info-benefits-list">
                {product.health_benefits.map((b, i) => (
                  <li key={i}><CheckCircle2 size={15} /> <span>{b}</span></li>
                ))}
              </ul>
            </div>
          )}

          {product.nutritional_highlights?.length > 0 && (
            <div className="pdetail-section">
              <h3 className="serif"><Sparkles size={18} /> Nutritional Highlights</h3>
              <div className="nutrition-grid">
                {product.nutritional_highlights.map((n, i) => (
                  <div key={i} className="nutrition-cell">
                    <span className="nut-label">{n.label}</span>
                    <span className="nut-val">{n.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="pdetail-meta-cards">
            <div>
              <strong>Suggested Uses</strong>
              <p>{(product.suggested_uses || []).join(" • ")}</p>
            </div>
            <div>
              <strong>Ingredients</strong>
              <p>{product.ingredients}</p>
            </div>
            <div>
              <strong><Package size={14} /> Storage Care</strong>
              <p>{product.storage_instructions}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Customer Reviews */}
      <section className="pdetail-reviews">
        <div className="reviews-left">
          <h2 className="serif">Customer Reviews ({product.reviews?.length || 0})</h2>
          {product.reviews?.length === 0 ? (
            <p className="section-subtitle">Be the first to review this harvest.</p>
          ) : (
            <div className="reviews-list">
              {product.reviews.map((r) => (
                <div key={r.id} className="review-card">
                  <div className="review-top">
                    <strong>{r.customer_name}</strong>
                    <span className="stars-row">
                      {Array.from({ length: r.rating }).map((_, idx) => (
                        <Star key={idx} size={14} fill="var(--gold-500)" color="var(--gold-500)" />
                      ))}
                    </span>
                  </div>
                  {r.title && <h4>{r.title}</h4>}
                  <p>{r.comment}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <form onSubmit={handleReviewSubmit} className="review-form-card">
          <h3 className="serif">Share Your Experience</h3>
          <div className="form-field">
            <label className="form-label">Your Name</label>
            <input
              required
              className="input"
              value={reviewForm.customer_name}
              onChange={(e) => setReviewForm({ ...reviewForm, customer_name: e.target.value })}
            />
          </div>
          <div className="form-field">
            <label className="form-label">Rating</label>
            <select
              className="select"
              value={reviewForm.rating}
              onChange={(e) => setReviewForm({ ...reviewForm, rating: Number(e.target.value) })}
            >
              <option value={5}>5 Stars — Exceptional</option>
              <option value={4}>4 Stars — Very Fresh</option>
              <option value={3}>3 Stars — Good</option>
              <option value={2}>2 Stars — Fair</option>
              <option value={1}>1 Star — Needs Improvement</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-label">Headline (Optional)</label>
            <input
              className="input"
              value={reviewForm.title}
              onChange={(e) => setReviewForm({ ...reviewForm, title: e.target.value })}
            />
          </div>
          <div className="form-field">
            <label className="form-label">Review</label>
            <textarea
              required
              rows={3}
              className="textarea"
              value={reviewForm.comment}
              onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={submittingReview}>
            {submittingReview ? "Submitting..." : "Submit Review"}
          </button>
        </form>
      </section>
    </div>
  );
}
