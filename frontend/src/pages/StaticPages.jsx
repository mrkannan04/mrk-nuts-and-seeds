import React, { useState } from "react";
import { ChevronDown, Mail, MapPin, MessageCircle, Phone } from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";

export function AboutPage() {
  const { settings } = useStore();
  return (
    <div className="container page-transition" style={{ padding: "3rem 0 4rem", maxWidth: "920px" }}>
      <span className="section-eyebrow">Our Craft &amp; Provenance</span>
      <h1 className="section-title">{settings.brand_name}</h1>
      <p style={{ fontSize: "1.12rem", color: "var(--gold-600)", fontWeight: 600, marginBottom: "1.5rem" }}>
        {settings.tagline}
      </p>
      <img
        src="/images/hero-luxury-nuts.png"
        alt="Mr. K Nuts and Seeds harvest"
        style={{ width: "100%", borderRadius: "20px", marginBottom: "2rem", border: "1px solid var(--border-warm)" }}
      />
      <div style={{ display: "grid", gap: "1.2rem", color: "var(--ink-700)", fontSize: "1rem" }}>
        <p>
          At <strong>{settings.brand_name}</strong>, we believe everyday nutrition deserves the same reverence as fine tea or single-estate coffee. Instead of blending anonymous wholesale lots, we source each harvest directly by origin—Goan W240 Cashews, Kashmiri snow-white walnut halves, Sangli sulphur-free black kishmish, and Bam Kimia &amp; Madinah Safawi dates.
        </p>
        <p>
          Every batch undergoes strict visual grading and moisture checks before being sealed in food-grade packaging. We never use bleaching sulphur, refined sugar glazes, or artificial polish oils—so what reaches your table is pure, honest whole food.
        </p>
      </div>
    </div>
  );
}

export function ContactPage() {
  const { settings, showToast } = useStore();
  const [form, setForm] = useState({ name: "", email: "", mobile: "", subject: "", message: "" });
  const [sending, setSending] = useState(false);
  const waNum = (settings.whatsapp_number || "").replace(/\D/g, "");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSending(true);
    try {
      const res = await publicApi.submitContact(form);
      showToast(res.message || "Message received!");
      setForm({ name: "", email: "", mobile: "", subject: "", message: "" });
    } catch (err) {
      showToast(err.response?.data?.detail || "Could not send message.", "error");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="container page-transition" style={{ padding: "3rem 0 4rem" }}>
      <div className="section-head">
        <span className="section-eyebrow">We Are Here To Help</span>
        <h1 className="section-title">Contact &amp; Bulk Gifting</h1>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1.1fr", gap: "2.5rem", alignItems: "start" }}>
        <div style={{ background: "var(--bg-ivory)", border: "1px solid var(--border-warm)", borderRadius: "16px", padding: "2rem", display: "grid", gap: "1.1rem" }}>
          <h2 className="serif" style={{ margin: 0 }}>Visit or Message Us</h2>
          <div style={{ display: "flex", gap: "0.75rem" }}><MapPin size={18} color="var(--forest-800)" /><span>{settings.address}</span></div>
          <div style={{ display: "flex", gap: "0.75rem" }}><Phone size={18} color="var(--forest-800)" /><span>{settings.phone_number}</span></div>
          <div style={{ display: "flex", gap: "0.75rem" }}><Mail size={18} color="var(--forest-800)" /><span>{settings.email}</span></div>
          <a
            href={`https://wa.me/${waNum}`}
            target="_blank"
            rel="noreferrer"
            className="btn btn-whatsapp"
            style={{ width: "fit-content" }}
          >
            <MessageCircle size={18} /> Chat Directly on WhatsApp
          </a>
        </div>

        <form onSubmit={handleSubmit} style={{ background: "var(--bg-ivory)", border: "1px solid var(--border-warm)", borderRadius: "16px", padding: "2rem", display: "grid", gap: "0.95rem" }}>
          <h2 className="serif" style={{ margin: 0 }}>Send an Inquiry</h2>
          <div className="form-field">
            <label className="form-label">Name *</label>
            <input required className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.85rem" }}>
            <div className="form-field">
              <label className="form-label">Email</label>
              <input type="email" className="input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div className="form-field">
              <label className="form-label">Mobile</label>
              <input className="input" value={form.mobile} onChange={(e) => setForm({ ...form, mobile: e.target.value })} />
            </div>
          </div>
          <div className="form-field">
            <label className="form-label">Subject</label>
            <input className="input" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Message *</label>
            <textarea required rows={4} className="textarea" value={form.message} onChange={(e) => setForm({ ...form, message: e.target.value })} />
          </div>
          <button type="submit" className="btn btn-primary" disabled={sending}>
            {sending ? "Sending..." : "Send Message"}
          </button>
        </form>
      </div>
    </div>
  );
}

const FAQS = [
  ["How does WhatsApp checkout work?", "When you complete your delivery details, your order is securely saved in our database with a unique Order ID and your WhatsApp opens with an itemized summary. Once you hit send, our team confirms stock and dispatches your order."],
  ["Are your raisins and dry figs sulphur-free?", "Yes. Our Black Kishmish, Yellow Kishmish, and Afghani Dry Figs are sun-dried naturally without sulphur dioxide bleaching or artificial oil glaze."],
  ["How should I store Kimia Dates and Kashmiri Walnuts?", "Soft Kimia Dates and delicate Omega-3 rich Kashmiri Walnuts stay freshest when refrigerated in an airtight container."],
  ["Can I order customized gift boxes for weddings or corporate events?", "Yes! Explore our Royal Heritage Gift Boxes or contact us via WhatsApp for bespoke branding, custom weight assortments, and bulk pricing."],
];

export function FaqPage() {
  const [openIdx, setOpenIdx] = useState(0);
  return (
    <div className="container page-transition" style={{ padding: "3rem 0 4rem", maxWidth: "820px" }}>
      <div className="section-head">
        <span className="section-eyebrow">Helpful Answers</span>
        <h1 className="section-title">Frequently Asked Questions</h1>
      </div>
      <div style={{ display: "grid", gap: "0.85rem" }}>
        {FAQS.map(([q, a], idx) => (
          <div key={idx} style={{ background: "var(--bg-ivory)", border: "1px solid var(--border-warm)", borderRadius: "12px", overflow: "hidden" }}>
            <button
              type="button"
              onClick={() => setOpenIdx(openIdx === idx ? -1 : idx)}
              style={{ width: "100%", padding: "1.1rem 1.25rem", background: "none", border: "none", display: "flex", justifyContent: "space-between", alignItems: "center", fontWeight: 700, fontSize: "1rem", color: "var(--forest-900)", cursor: "pointer", textAlign: "left" }}
            >
              <span>{q}</span>
              <ChevronDown size={18} style={{ transform: openIdx === idx ? "rotate(180deg)" : "none", transition: "transform 0.2s" }} />
            </button>
            {openIdx === idx && <p style={{ padding: "0 1.25rem 1.1rem", margin: 0, color: "var(--ink-700)" }}>{a}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}

export function PolicyPage({ title, type }) {
  const { settings } = useStore();
  return (
    <div className="container page-transition" style={{ padding: "3rem 0 4rem", maxWidth: "840px" }}>
      <span className="section-eyebrow">Legal &amp; Trust</span>
      <h1 className="section-title">{title}</h1>
      <div style={{ background: "var(--bg-ivory)", border: "1px solid var(--border-warm)", borderRadius: "16px", padding: "2rem", display: "grid", gap: "1rem", color: "var(--ink-700)" }}>
        {type === "privacy" ? (
          <>
            <p><strong>{settings.brand_name}</strong> respects your privacy. Customer names, mobile numbers, and delivery addresses collected during checkout are used solely for order fulfillment, WhatsApp confirmation, and invoicing.</p>
            <p>We never sell or rent your personal contact information to third-party marketers. For data requests, reach us at {settings.email}.</p>
          </>
        ) : (
          <>
            <p>Orders placed on <strong>{settings.brand_name}</strong> are logged as Pending and confirmed manually after WhatsApp verification and stock confirmation.</p>
            <p>Natural agricultural produce may show slight seasonal variations in kernel size and hue. Any damaged or compromised seal reported within 48 hours of delivery is eligible for replacement.</p>
          </>
        )}
      </div>
    </div>
  );
}
