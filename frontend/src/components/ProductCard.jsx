import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";
import {
  CheckCircle2,
  Heart,
  Info,
  Leaf,
  Package,
  ShoppingBag,
  Sparkles,
  X,
} from "lucide-react";
import { useStore } from "../context/StoreContext";
import "./ProductCard.css";

export default function ProductCard({ product }) {
  const { addToCart, wishlistIds, toggleWishlist, formatPrice, settings } = useStore();
  const variants = product.variants || [];
  const defaultVar = variants.find((v) => v.is_default) || variants[0];
  const [selectedVariantId, setSelectedVariantId] = useState(defaultVar?.id);
  const [infoOpen, setInfoOpen] = useState(false);
  const [pinnedByClick, setPinnedByClick] = useState(false);
  const hoverTimerRef = useRef(null);
  const cardRef = useRef(null);
  const isEnquiryOnly = !!product.is_price_on_request;
  const waNum = (settings?.whatsapp_number || "918190987827").replace(/\D/g, "");
  const getWaEnquiryUrl = (weight) =>
    `https://wa.me/${waNum}?text=${encodeURIComponent(
      `Hello ${settings?.brand_name || "Mr. K Nuts and Seeds"}, I would like to know the current price and order ${product.name} (${weight || "250g"}).`
    )}`;

  useEffect(() => {
    if (defaultVar && !variants.some((v) => v.id === selectedVariantId)) {
      setSelectedVariantId(defaultVar.id);
    }
  }, [product, defaultVar, variants, selectedVariantId]);

  const activeVariant = variants.find((v) => v.id === selectedVariantId) || defaultVar;
  const isWishlisted = wishlistIds.includes(product.id);
  const inStock = activeVariant ? activeVariant.stock_quantity > 0 : false;
  const isLowStock = activeVariant && activeVariant.stock_quantity > 0 && activeVariant.stock_quantity <= activeVariant.low_stock_threshold;

  const handleMouseEnter = () => {
    if (window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      clearTimeout(hoverTimerRef.current);
      hoverTimerRef.current = setTimeout(() => {
        setInfoOpen(true);
      }, 140);
    }
  };

  const handleMouseLeave = () => {
    clearTimeout(hoverTimerRef.current);
    if (!pinnedByClick) {
      setInfoOpen(false);
    }
  };

  const handleToggleInfoTap = (e) => {
    e.preventDefault();
    e.stopPropagation();
    clearTimeout(hoverTimerRef.current);
    if (infoOpen && pinnedByClick) {
      setInfoOpen(false);
      setPinnedByClick(false);
    } else {
      setInfoOpen(true);
      setPinnedByClick(true);
    }
  };

  useEffect(() => {
    return () => clearTimeout(hoverTimerRef.current);
  }, []);

  const handleCloseInfo = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setInfoOpen(false);
    setPinnedByClick(false);
  };

  const panelContent = (
    <div
      className="product-info-panel"
      role="dialog"
      aria-label={`${product.name} detailed information`}
      onClick={(e) => e.stopPropagation()}
    >
      <div className="info-panel-head">
        <div>
          <span className="info-origin">{product.origin || product.category_name}</span>
          <h4 className="serif">{product.name}</h4>
        </div>
        <button
          type="button"
          className="info-close-btn"
          onClick={handleCloseInfo}
          aria-label="Close product details"
        >
          <X size={16} />
        </button>
      </div>

      <div className="info-panel-scroll">
        <p className="info-description">{product.description}</p>

        {/* Health Benefits */}
        {product.health_benefits?.length > 0 && (
          <div className="info-block">
            <h5><Leaf size={14} /> Pure Wellness Highlights</h5>
            <ul className="info-benefits-list">
              {product.health_benefits.map((b, i) => (
                <li key={i}><CheckCircle2 size={13} /> <span>{b}</span></li>
              ))}
            </ul>
          </div>
        )}

        {/* Nutritional Highlights */}
        {product.nutritional_highlights?.length > 0 && (
          <div className="info-block">
            <h5><Sparkles size={14} /> Nutritional Highlights</h5>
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

        {/* Suggested Uses */}
        {product.suggested_uses?.length > 0 && (
          <div className="info-block">
            <h5>Suggested Uses</h5>
            <div className="uses-tags">
              {product.suggested_uses.map((u, i) => (
                <span key={i} className="use-tag">{u}</span>
              ))}
            </div>
          </div>
        )}

        {/* Ingredients & Storage */}
        <div className="info-two-col">
          <div>
            <h5>Ingredients</h5>
            <p className="info-small">{product.ingredients}</p>
          </div>
          <div>
            <h5><Package size={13} /> Storage</h5>
            <p className="info-small">{product.storage_instructions}</p>
          </div>
        </div>
      </div>

      {/* Interactive Weight + Add to Cart inside Panel */}
      <div className="info-panel-foot">
        <div className="info-weights-row">
          {variants.map((v) => (
            <button
              key={v.id}
              type="button"
              className={`variant-pill ${v.id === activeVariant?.id ? "selected" : ""}`}
              onClick={() => setSelectedVariantId(v.id)}
            >
              {isEnquiryOnly ? v.weight_label : `${v.weight_label} • ${formatPrice(v.final_price)}`}
            </button>
          ))}
        </div>
        <div className="info-cta-row">
          {isEnquiryOnly ? (
            <a
              href={getWaEnquiryUrl(activeVariant?.weight_label)}
              target="_blank"
              rel="noreferrer"
              className="btn btn-whatsapp btn-sm"
              style={{ flex: 1 }}
            >
              Enquire &amp; Order ({activeVariant?.weight_label}) on WhatsApp
            </a>
          ) : (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              style={{ flex: 1 }}
              disabled={!inStock}
              onClick={() => addToCart(product, activeVariant, 1)}
            >
              <ShoppingBag size={15} />
              {inStock
                ? `Add ${activeVariant?.weight_label} — ${formatPrice(activeVariant?.final_price)}`
                : "Out of Stock"}
            </button>
          )}
          <Link to={`/product/${product.slug}`} className="btn btn-ghost btn-sm">
            Reviews
          </Link>
        </div>
      </div>
    </div>
  );

  const isMobileViewport = typeof window !== "undefined" && window.innerWidth <= 640;

  return (
    <article
      ref={cardRef}
      className={`product-card ${infoOpen ? "info-active" : ""}`}
      onMouseLeave={handleMouseLeave}
    >
      {/* Image Stage */}
      <div className="product-media">
        <Link to={`/product/${product.slug}`} className="product-img-link">
          <img
            src={product.primary_image || "/images/prod-cashew.png"}
            alt={product.name}
            className="product-img"
            loading="lazy"
          />
        </Link>

        {/* Top Badges */}
        <div className="product-badges-top">
          {product.badge && <span className="badge badge-forest">{product.badge}</span>}
          {activeVariant && activeVariant.discount_percent > 0 && (
            <span className="badge badge-gold">-{Math.round(activeVariant.discount_percent)}%</span>
          )}
        </div>

        {/* Wishlist Action */}
        <button
          type="button"
          className={`wishlist-btn ${isWishlisted ? "wishlisted" : ""}`}
          onClick={() => toggleWishlist(product.id, product.name)}
          aria-label={isWishlisted ? "Remove from wishlist" : "Save to wishlist"}
        >
          <Heart size={17} fill={isWishlisted ? "currentColor" : "none"} />
        </button>

        {/* Interactive Info Trigger Strip (Hover or Tap reveals panel without page navigation) */}
        <button
          type="button"
          className="quick-info-trigger"
          onMouseEnter={handleMouseEnter}
          onClick={handleToggleInfoTap}
          aria-expanded={infoOpen}
        >
          <Info size={14} />
          <span>{infoOpen ? "Hide Nutrition & Details" : "Hover or Tap: Benefits & Nutrition"}</span>
        </button>
      </div>

      {/* Card Body */}
      <div className="product-body" onMouseEnter={handleMouseEnter}>
        <div className="product-meta-row">
          <span className="product-cat">{product.category_name}</span>
          <span className={`stock-dot ${inStock ? (isLowStock ? "low" : "in") : "out"}`}>
            {inStock
              ? isLowStock
                ? `Only ${activeVariant.stock_quantity} left`
                : "In Stock"
              : "Out of Stock"}
          </span>
        </div>

        <Link to={`/product/${product.slug}`} className="product-name serif">
          {product.name}
        </Link>

        {product.short_tagline && (
          <p className="product-tagline">{product.short_tagline}</p>
        )}

        {/* Weight Variant Selector */}
        {variants.length > 0 && (
          <div className="variant-pills" role="group" aria-label="Select weight">
            {variants.map((v) => (
              <button
                key={v.id}
                type="button"
                className={`variant-pill ${v.id === activeVariant?.id ? "selected" : ""} ${v.stock_quantity === 0 ? "depleted" : ""}`}
                onClick={() => setSelectedVariantId(v.id)}
              >
                {v.weight_label}
              </button>
            ))}
          </div>
        )}

        {/* Price + Add to Cart / WhatsApp Enquiry Row */}
        <div className="product-footer-row">
          <div className="price-stack">
            {isEnquiryOnly ? (
              <span className="price-current" style={{ fontSize: "0.92rem", color: "var(--gold-600)" }}>
                Rate on WhatsApp
              </span>
            ) : (
              <>
                <span className="price-current">
                  {activeVariant ? formatPrice(activeVariant.final_price) : "—"}
                </span>
                {activeVariant && activeVariant.discount_percent > 0 && (
                  <span className="price-mrp">{formatPrice(activeVariant.price)}</span>
                )}
              </>
            )}
          </div>

          {isEnquiryOnly ? (
            <a
              href={getWaEnquiryUrl(activeVariant?.weight_label)}
              target="_blank"
              rel="noreferrer"
              className="btn btn-whatsapp btn-sm add-cart-btn"
            >
              <span>WhatsApp Rate</span>
            </a>
          ) : (
            <button
              type="button"
              className="btn btn-primary btn-sm add-cart-btn"
              disabled={!inStock}
              onClick={() => addToCart(product, activeVariant, 1)}
            >
              <ShoppingBag size={15} />
              <span>{inStock ? "Add to Cart" : "Sold Out"}</span>
            </button>
          )}
        </div>
      </div>

      {/* Inline / Popover Product Information Panel (Portal bottom-sheet on mobile) */}
      {infoOpen &&
        (isMobileViewport
          ? createPortal(
              <div className="mobile-info-backdrop" onClick={handleCloseInfo}>
                {panelContent}
              </div>,
              document.body
            )
          : panelContent)}
    </article>
  );
}
