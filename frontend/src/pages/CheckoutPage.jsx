import React, { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, ExternalLink, MessageCircle, ShieldCheck, ShoppingBag } from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";
import "./CheckoutPage.css";

export default function CheckoutPage() {
  const {
    cartItems,
    cartQuote,
    couponCode,
    setCouponCode,
    clearCart,
    formatPrice,
    showToast,
  } = useStore();

  const [form, setForm] = useState({
    customer_name: "",
    mobile: "",
    delivery_address: "",
    notes: "",
  });
  const [couponInput, setCouponInput] = useState(couponCode || "");
  const [submitting, setSubmitting] = useState(false);
  const [orderConfirmation, setOrderConfirmation] = useState(null);

  const handleApplyCoupon = (e) => {
    e.preventDefault();
    setCouponCode(couponInput.trim().toUpperCase());
  };

  const handleSubmitOrder = async (e) => {
    e.preventDefault();
    if (cartItems.length === 0) return;

    setSubmitting(true);
    try {
      const payload = {
        customer_name: form.customer_name.trim(),
        mobile: form.mobile.trim(),
        delivery_address: form.delivery_address.trim(),
        notes: form.notes.trim() || null,
        coupon_code: couponCode || null,
        items: cartItems.map((it) =>
          it.is_custom_mix
            ? {
                is_custom_mix: true,
                quantity: it.quantity,
                custom_mix_weight_grams: it.custom_mix_weight_grams,
                custom_mix_items: it.custom_mix_items,
                custom_mix_name: it.product_name,
              }
            : {
                variant_id: it.variant_id,
                quantity: it.quantity,
              }
        ),
      };

      const res = await publicApi.checkoutWhatsApp(payload);
      setOrderConfirmation(res);
      clearCart();
      window.scrollTo({ top: 0, left: 0, behavior: "instant" });
      showToast(`Order ${res.order.order_number} saved! Redirecting to WhatsApp...`);
      window.open(res.whatsapp_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      showToast(err.response?.data?.detail || "Could not place order. Please review your details.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  if (orderConfirmation) {
    const { order, whatsapp_url, whatsapp_message } = orderConfirmation;
    return (
      <div className="container checkout-confirm-wrap page-transition">
        <div className="confirm-card">
          <div className="confirm-icon"><CheckCircle2 size={44} /></div>
          <span className="badge badge-warning">Status: {order.status} (Awaiting Admin Confirmation)</span>
          <h1 className="serif">Order Placed &amp; Ready for WhatsApp!</h1>
          <p>
            Your order <strong>{order.order_number}</strong> has been securely recorded in our system.
            Complete sending the pre-filled WhatsApp message below so our team can confirm &amp; dispatch your harvest.
          </p>

          <div className="confirm-actions">
            <a href={whatsapp_url} target="_blank" rel="noreferrer" className="btn btn-whatsapp">
              <MessageCircle size={18} /> Open WhatsApp Order Chat <ExternalLink size={15} />
            </a>
            <Link to="/shop" className="btn btn-outline">Continue Shopping</Link>
          </div>

          <div className="wa-preview-box">
            <h4>Formatted WhatsApp Order Summary</h4>
            <pre>{whatsapp_message}</pre>
          </div>
        </div>
      </div>
    );
  }

  if (cartItems.length === 0) {
    return (
      <div className="container checkout-empty page-transition">
        <ShoppingBag size={48} strokeWidth={1.3} />
        <h2 className="serif">Your cart is empty</h2>
        <p>Add dry fruits, nuts, dates, or a custom mix before checking out.</p>
        <Link to="/shop" className="btn btn-primary">Browse Products</Link>
      </div>
    );
  }

  return (
    <div className="container checkout-page page-transition">
      <div className="checkout-head">
        <span className="section-eyebrow">Direct WhatsApp Concierge</span>
        <h1 className="section-title">Complete Your Order</h1>
      </div>

      <div className="checkout-grid">
        <form onSubmit={handleSubmitOrder} className="checkout-form-card">
          <h2 className="serif">Delivery Information</h2>
          <div className="form-field">
            <label className="form-label">Full Name *</label>
            <input
              required
              className="input"
              placeholder="e.g. Ananya Sharma"
              value={form.customer_name}
              onChange={(e) => setForm({ ...form, customer_name: e.target.value })}
            />
          </div>

          <div className="form-field">
            <label className="form-label">Mobile / WhatsApp Number *</label>
            <input
              required
              className="input"
              placeholder="e.g. +91 98765 43210"
              value={form.mobile}
              onChange={(e) => setForm({ ...form, mobile: e.target.value })}
            />
          </div>

          <div className="form-field">
            <label className="form-label">Complete Delivery Address *</label>
            <textarea
              required
              rows={3}
              className="textarea"
              placeholder="House/Flat no., Street, Landmark, City, Pincode"
              value={form.delivery_address}
              onChange={(e) => setForm({ ...form, delivery_address: e.target.value })}
            />
          </div>

          <div className="form-field">
            <label className="form-label">Order Notes / Gift Message (Optional)</label>
            <textarea
              rows={2}
              className="textarea"
              placeholder="Preferred delivery window or gift card message..."
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
            />
          </div>

          <div className="checkout-trust">
            <ShieldCheck size={18} />
            <span>
              Your order is saved with a unique Order ID first, then sent via WhatsApp for personal confirmation by our team.
            </span>
          </div>

          <button
            type="submit"
            className="btn btn-whatsapp"
            style={{ width: "100%", padding: "0.95rem" }}
            disabled={submitting || (cartQuote && !cartQuote.all_in_stock)}
          >
            <MessageCircle size={19} />
            {submitting
              ? "Saving Order & Preparing WhatsApp..."
              : `Place Order via WhatsApp (${formatPrice(cartQuote?.grand_total || 0)})`}
          </button>
        </form>

        {/* Order Summary */}
        <aside className="checkout-summary-card">
          <h2 className="serif">Order Summary</h2>
          <div className="summary-items">
            {(cartQuote?.items || cartItems).map((it, idx) => (
              <div key={idx} className="summary-item-row">
                <div>
                  <strong>{it.product_name}</strong>
                  <small>{it.weight_label} × {it.quantity}</small>
                </div>
                <span>{formatPrice(it.line_total ?? it.unit_price * it.quantity)}</span>
              </div>
            ))}
          </div>

          <form onSubmit={handleApplyCoupon} className="coupon-row" style={{ margin: "1rem 0" }}>
            <div className="coupon-input-wrap">
              <input
                type="text"
                placeholder="Apply Coupon (e.g. PURE10)"
                value={couponInput}
                onChange={(e) => setCouponInput(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-ghost btn-sm">Apply</button>
          </form>
          {cartQuote?.coupon_message && (
            <p className={`coupon-msg ${cartQuote.coupon_code ? "ok" : "err"}`}>{cartQuote.coupon_message}</p>
          )}

          {cartQuote && (
            <div className="cart-totals">
              <div><span>Subtotal</span><span>{formatPrice(cartQuote.subtotal)}</span></div>
              {cartQuote.discount_amount > 0 && (
                <div className="discount-line">
                  <span>Coupon Discount ({cartQuote.coupon_code})</span>
                  <span>-{formatPrice(cartQuote.discount_amount)}</span>
                </div>
              )}
              <div>
                <span>Delivery Fee</span>
                <span>{cartQuote.delivery_charge === 0 ? "FREE" : formatPrice(cartQuote.delivery_charge)}</span>
              </div>
              <div>
                <span>{cartQuote.tax_label} ({cartQuote.tax_rate}%)</span>
                <span>{formatPrice(cartQuote.tax_amount)}</span>
              </div>
              <div className="grand-total-row">
                <span>Grand Total</span>
                <span>{formatPrice(cartQuote.grand_total)}</span>
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
