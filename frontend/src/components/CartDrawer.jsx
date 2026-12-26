import React, { useState } from "react";
import { createPortal } from "react-dom";
import { useNavigate } from "react-router-dom";
import { Minus, Plus, ShoppingBag, Tag, Trash2, Truck, X } from "lucide-react";
import { useStore } from "../context/StoreContext";
import "./CartDrawer.css";

export default function CartDrawer() {
  const {
    cartOpen,
    setCartOpen,
    cartItems,
    cartQuote,
    quoteLoading,
    couponCode,
    setCouponCode,
    updateCartItemQuantity,
    changeCartItemVariant,
    removeFromCart,
    formatPrice,
    settings,
  } = useStore();
  const [couponInput, setCouponInput] = useState(couponCode || "");
  const navigate = useNavigate();

  if (!cartOpen) return null;

  const threshold = cartQuote?.free_delivery_threshold ?? settings.free_delivery_threshold ?? 1499;
  const subtotal = cartQuote?.subtotal ?? cartItems.reduce((s, i) => s + i.unit_price * i.quantity, 0);
  const remainingForFree = Math.max(0, threshold - subtotal);
  const progressPct = Math.min(100, (subtotal / Math.max(1, threshold)) * 100);

  const handleApplyCoupon = (e) => {
    e.preventDefault();
    setCouponCode(couponInput.trim().toUpperCase());
  };

  return createPortal(
    <div className="cart-backdrop" onClick={() => setCartOpen(false)}>
      <aside className="cart-drawer" onClick={(e) => e.stopPropagation()} aria-label="Shopping Cart">
        <div className="cart-head">
          <div className="cart-head-title">
            <ShoppingBag size={20} />
            <h3 className="serif">Your Harvest Bag</h3>
          </div>
          <button className="icon-btn" onClick={() => setCartOpen(false)} aria-label="Close cart">
            <X size={20} />
          </button>
        </div>

        {/* Free delivery meter */}
        {cartItems.length > 0 && (
          <div className="free-ship-banner">
            <div className="free-ship-text">
              <Truck size={15} />
              {remainingForFree === 0 ? (
                <span>Complimentary delivery unlocked!</span>
              ) : (
                <span>Add <strong>{formatPrice(remainingForFree)}</strong> more for free delivery</span>
              )}
            </div>
            <div className="free-ship-bar">
              <div className="free-ship-fill" style={{ width: `${progressPct}%` }} />
            </div>
          </div>
        )}

        <div className="cart-items-scroll">
          {cartItems.length === 0 ? (
            <div className="cart-empty">
              <ShoppingBag size={42} strokeWidth={1.3} />
              <h4 className="serif">Your pantry bag is empty</h4>
              <p>Explore hand-picked cashews, soaked almonds, Kimia dates, and custom mixes.</p>
              <button
                className="btn btn-primary"
                onClick={() => {
                  setCartOpen(false);
                  navigate("/shop");
                }}
              >
                Explore Products
              </button>
            </div>
          ) : (
            cartItems.map((item) => {
              const quoteLine = cartQuote?.items?.find((q) =>
                item.is_custom_mix ? q.is_custom_mix && q.product_name === item.product_name : q.variant_id === item.variant_id
              );
              const outOfStock = quoteLine ? !quoteLine.in_stock : false;
              return (
                <div key={item.key} className="cart-item">
                  <img src={item.image_url || "/images/prod-cashew.png"} alt={item.product_name} className="cart-item-img" />
                  <div className="cart-item-info">
                    <div className="cart-item-top">
                      <strong>{item.product_name}</strong>
                      <button
                        type="button"
                        className="cart-remove"
                        onClick={() => removeFromCart(item.key)}
                        aria-label={`Remove ${item.product_name}`}
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>

                    {/* Weight selector in cart */}
                    {!item.is_custom_mix && item.variants?.length > 1 ? (
                      <select
                        className="cart-weight-select"
                        value={item.variant_id}
                        onChange={(e) => {
                          const nv = item.variants.find((v) => v.id === Number(e.target.value));
                          if (nv) changeCartItemVariant(item.key, nv);
                        }}
                      >
                        {item.variants.map((v) => (
                          <option key={v.id} value={v.id}>
                            {v.weight_label} — {formatPrice(v.final_price)}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span className="cart-weight-label">{item.weight_label}</span>
                    )}

                    {outOfStock && (
                      <span className="cart-stock-warn">
                        Only {quoteLine.available_stock} in stock
                      </span>
                    )}

                    <div className="cart-item-bottom">
                      <div className="qty-stepper">
                        <button type="button" onClick={() => updateCartItemQuantity(item.key, item.quantity - 1)}>
                          <Minus size={13} />
                        </button>
                        <span>{item.quantity}</span>
                        <button type="button" onClick={() => updateCartItemQuantity(item.key, item.quantity + 1)}>
                          <Plus size={13} />
                        </button>
                      </div>
                      <span className="cart-line-price">
                        {formatPrice((quoteLine?.unit_price ?? item.unit_price) * item.quantity)}
                      </span>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {cartItems.length > 0 && (
          <div className="cart-footer">
            {/* Coupon Box */}
            <form onSubmit={handleApplyCoupon} className="coupon-row">
              <div className="coupon-input-wrap">
                <Tag size={14} />
                <input
                  type="text"
                  placeholder="Coupon (e.g. PURE10)"
                  value={couponInput}
                  onChange={(e) => setCouponInput(e.target.value)}
                />
              </div>
              <button type="submit" className="btn btn-ghost btn-sm">Apply</button>
              {couponCode && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => {
                    setCouponInput("");
                    setCouponCode("");
                  }}
                >
                  Clear
                </button>
              )}
            </form>
            {cartQuote?.coupon_message && (
              <div className={`coupon-msg ${cartQuote.coupon_code ? "ok" : "err"}`}>
                {cartQuote.coupon_message}
              </div>
            )}

            <div className="cart-totals">
              <div><span>Subtotal</span><span>{formatPrice(cartQuote?.subtotal ?? subtotal)}</span></div>
              {cartQuote?.discount_amount > 0 && (
                <div className="discount-line">
                  <span>Discount ({cartQuote.coupon_code})</span>
                  <span>-{formatPrice(cartQuote.discount_amount)}</span>
                </div>
              )}
              <div>
                <span>Delivery</span>
                <span>{cartQuote?.delivery_charge === 0 ? "FREE" : formatPrice(cartQuote?.delivery_charge ?? settings.delivery_charge)}</span>
              </div>
              <div>
                <span>{cartQuote?.tax_label || "GST"} ({cartQuote?.tax_rate ?? settings.tax_rate}%)</span>
                <span>{formatPrice(cartQuote?.tax_amount ?? 0)}</span>
              </div>
              <div className="grand-total-row">
                <span>Estimated Total</span>
                <span>{quoteLoading ? "..." : formatPrice(cartQuote?.grand_total ?? subtotal)}</span>
              </div>
            </div>

            <div className="cart-actions">
              <button
                type="button"
                className="btn btn-primary"
                style={{ width: "100%" }}
                disabled={cartQuote && !cartQuote.all_in_stock}
                onClick={() => {
                  setCartOpen(false);
                  navigate("/checkout");
                }}
              >
                Proceed to WhatsApp Checkout
              </button>
            </div>
          </div>
        )}
      </aside>
    </div>,
    document.body
  );
}
