import React, { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { adminApi } from "../../services/api";
import { useStore } from "../../context/StoreContext";

export default function AdminMarketingPage() {
  const { formatPrice, showToast, refreshStorefront } = useStore();
  const [tab, setTab] = useState("coupons");

  const [banners, setBanners] = useState([]);
  const [coupons, setCoupons] = useState([]);
  const [testimonials, setTestimonials] = useState([]);
  const [reviews, setReviews] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [messages, setMessages] = useState([]);

  const [couponForm, setCouponForm] = useState({
    code: "",
    description: "",
    discount_type: "percentage",
    discount_value: 10,
    min_order_amount: 500,
    is_active: true,
  });
  const [bannerForm, setBannerForm] = useState({
    title: "",
    subtitle: "",
    cta_text: "Shop Now",
    cta_link: "/shop",
    image_url: "/images/hero-luxury-nuts.png",
    badge_text: "SPECIAL OFFER",
    position: "promo",
    is_active: true,
    sort_order: 1,
  });
  const [testiForm, setTestiForm] = useState({
    customer_name: "",
    location: "",
    rating: 5,
    quote: "",
    product_bought: "",
    is_featured: true,
    is_active: true,
  });
  const [expenseForm, setExpenseForm] = useState({
    title: "",
    category: "procurement",
    amount: "",
    expense_date: new Date().toISOString().slice(0, 10),
    notes: "",
  });

  const loadAll = async () => {
    const [b, c, t, r, e, m] = await Promise.all([
      adminApi.listBanners(),
      adminApi.listCoupons(),
      adminApi.listTestimonials(),
      adminApi.listReviews(),
      adminApi.listExpenses(),
      adminApi.listContactMessages(),
    ]);
    setBanners(b);
    setCoupons(c);
    setTestimonials(t);
    setReviews(r);
    setExpenses(e);
    setMessages(m);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const addCoupon = async (e) => {
    e.preventDefault();
    try {
      await adminApi.createCoupon({
        ...couponForm,
        discount_value: Number(couponForm.discount_value),
        min_order_amount: Number(couponForm.min_order_amount || 0),
      });
      setCouponForm({ code: "", description: "", discount_type: "percentage", discount_value: 10, min_order_amount: 500, is_active: true });
      showToast("Coupon created");
      loadAll();
      refreshStorefront();
    } catch (err) {
      showToast(err.response?.data?.detail || "Error creating coupon", "error");
    }
  };

  const addBanner = async (e) => {
    e.preventDefault();
    await adminApi.createBanner(bannerForm);
    setBannerForm({ ...bannerForm, title: "", subtitle: "" });
    showToast("Banner added");
    loadAll();
    refreshStorefront();
  };

  const addTestimonial = async (e) => {
    e.preventDefault();
    await adminApi.createTestimonial(testiForm);
    setTestiForm({ customer_name: "", location: "", rating: 5, quote: "", product_bought: "", is_featured: true, is_active: true });
    showToast("Testimonial added");
    loadAll();
    refreshStorefront();
  };

  const addExpense = async (e) => {
    e.preventDefault();
    await adminApi.createExpense({ ...expenseForm, amount: Number(expenseForm.amount) });
    setExpenseForm({ title: "", category: "procurement", amount: "", expense_date: new Date().toISOString().slice(0, 10), notes: "" });
    showToast("Expense recorded");
    loadAll();
  };

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Marketing, Reviews &amp; Expenses</h1>
          <p>Manage coupons, homepage banners, customer testimonials, reviews, and operating expenses.</p>
        </div>
      </div>

      <div className="admin-tabs">
        {[
          ["coupons", "Coupon Codes"],
          ["banners", "Homepage Banners"],
          ["testimonials", "Testimonials"],
          ["reviews", "Product Reviews"],
          ["expenses", "Business Expenses"],
          ["inbox", `Contact Inbox (${messages.filter((m) => !m.is_resolved).length})`],
        ].map(([k, label]) => (
          <button key={k} className={`cat-pill ${tab === k ? "active" : ""}`} onClick={() => setTab(k)}>
            {label}
          </button>
        ))}
      </div>

      {tab === "coupons" && (
        <div style={{ display: "grid", gridTemplateColumns: "0.85fr 1.15fr", gap: "1.35rem" }}>
          <form onSubmit={addCoupon} className="admin-card" style={{ display: "grid", gap: "0.8rem", alignSelf: "start" }}>
            <h3 className="serif" style={{ margin: 0 }}>Create Coupon</h3>
            <input required className="input" placeholder="Code (e.g. HARVEST20)" value={couponForm.code} onChange={(e) => setCouponForm({ ...couponForm, code: e.target.value })} />
            <input className="input" placeholder="Description" value={couponForm.description} onChange={(e) => setCouponForm({ ...couponForm, description: e.target.value })} />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.6rem" }}>
              <select className="select" value={couponForm.discount_type} onChange={(e) => setCouponForm({ ...couponForm, discount_type: e.target.value })}>
                <option value="percentage">Percentage (%)</option>
                <option value="fixed">Fixed Amount</option>
              </select>
              <input type="number" required className="input" placeholder="Value" value={couponForm.discount_value} onChange={(e) => setCouponForm({ ...couponForm, discount_value: e.target.value })} />
            </div>
            <input type="number" className="input" placeholder="Min Order Amount" value={couponForm.min_order_amount} onChange={(e) => setCouponForm({ ...couponForm, min_order_amount: e.target.value })} />
            <button type="submit" className="btn btn-primary btn-sm">Save Coupon</button>
          </form>

          <div className="admin-card admin-table-wrap">
            <table className="admin-table">
              <thead><tr><th>Code</th><th>Discount</th><th>Min Order</th><th>Used</th><th></th></tr></thead>
              <tbody>
                {coupons.map((c) => (
                  <tr key={c.id}>
                    <td><strong>{c.code}</strong><div style={{ fontSize: "0.76rem", color: "var(--ink-500)" }}>{c.description}</div></td>
                    <td>{c.discount_type === "percentage" ? `${c.discount_value}%` : formatPrice(c.discount_value)}</td>
                    <td>{formatPrice(c.min_order_amount)}</td>
                    <td>{c.used_count}</td>
                    <td><button className="btn btn-ghost btn-sm" onClick={() => { adminApi.deleteCoupon(c.id).then(loadAll); }}><Trash2 size={14} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "banners" && (
        <div style={{ display: "grid", gridTemplateColumns: "0.85fr 1.15fr", gap: "1.35rem" }}>
          <form onSubmit={addBanner} className="admin-card" style={{ display: "grid", gap: "0.8rem", alignSelf: "start" }}>
            <h3 className="serif" style={{ margin: 0 }}>Add Banner</h3>
            <input required className="input" placeholder="Headline" value={bannerForm.title} onChange={(e) => setBannerForm({ ...bannerForm, title: e.target.value })} />
            <textarea rows={2} className="textarea" placeholder="Subtitle" value={bannerForm.subtitle} onChange={(e) => setBannerForm({ ...bannerForm, subtitle: e.target.value })} />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.6rem" }}>
              <select className="select" value={bannerForm.position} onChange={(e) => setBannerForm({ ...bannerForm, position: e.target.value })}>
                <option value="hero">Hero</option>
                <option value="promo">Promo Band</option>
              </select>
              <input className="input" placeholder="CTA Link (/shop)" value={bannerForm.cta_link} onChange={(e) => setBannerForm({ ...bannerForm, cta_link: e.target.value })} />
            </div>
            <input className="input" placeholder="Image URL" value={bannerForm.image_url} onChange={(e) => setBannerForm({ ...bannerForm, image_url: e.target.value })} />
            <button type="submit" className="btn btn-primary btn-sm">Add Banner</button>
          </form>

          <div className="admin-card admin-table-wrap">
            <table className="admin-table">
              <thead><tr><th>Position</th><th>Title</th><th>CTA</th><th></th></tr></thead>
              <tbody>
                {banners.map((b) => (
                  <tr key={b.id}>
                    <td><span className="badge badge-gold">{b.position}</span></td>
                    <td><strong>{b.title}</strong></td>
                    <td>{b.cta_text} ({b.cta_link})</td>
                    <td><button className="btn btn-ghost btn-sm" onClick={() => adminApi.deleteBanner(b.id).then(loadAll)}><Trash2 size={14} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "testimonials" && (
        <div style={{ display: "grid", gridTemplateColumns: "0.85fr 1.15fr", gap: "1.35rem" }}>
          <form onSubmit={addTestimonial} className="admin-card" style={{ display: "grid", gap: "0.8rem", alignSelf: "start" }}>
            <h3 className="serif" style={{ margin: 0 }}>Add Customer Testimonial</h3>
            <input required className="input" placeholder="Customer Name" value={testiForm.customer_name} onChange={(e) => setTestiForm({ ...testiForm, customer_name: e.target.value })} />
            <input className="input" placeholder="City / Location" value={testiForm.location} onChange={(e) => setTestiForm({ ...testiForm, location: e.target.value })} />
            <input className="input" placeholder="Product Bought" value={testiForm.product_bought} onChange={(e) => setTestiForm({ ...testiForm, product_bought: e.target.value })} />
            <textarea required rows={3} className="textarea" placeholder="Testimonial quote..." value={testiForm.quote} onChange={(e) => setTestiForm({ ...testiForm, quote: e.target.value })} />
            <button type="submit" className="btn btn-primary btn-sm">Add Testimonial</button>
          </form>

          <div className="admin-card admin-table-wrap">
            <table className="admin-table">
              <thead><tr><th>Customer</th><th>Quote</th><th></th></tr></thead>
              <tbody>
                {testimonials.map((t) => (
                  <tr key={t.id}>
                    <td><strong>{t.customer_name}</strong><div><small>{t.location}</small></div></td>
                    <td>{t.quote}</td>
                    <td><button className="btn btn-ghost btn-sm" onClick={() => adminApi.deleteTestimonial(t.id).then(loadAll)}><Trash2 size={14} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "reviews" && (
        <div className="admin-card admin-table-wrap">
          <table className="admin-table">
            <thead><tr><th>Product</th><th>Customer</th><th>Rating</th><th>Comment</th><th>Status</th></tr></thead>
            <tbody>
              {reviews.map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.product_name}</strong></td>
                  <td>{r.customer_name}</td>
                  <td>{r.rating} ★</td>
                  <td>{r.comment}</td>
                  <td>
                    <button
                      className={`badge ${r.is_approved ? "badge-success" : "badge-danger"}`}
                      style={{ border: "none", cursor: "pointer" }}
                      onClick={() => adminApi.toggleReview(r.id).then(loadAll)}
                    >
                      {r.is_approved ? "Approved" : "Hidden"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "expenses" && (
        <div style={{ display: "grid", gridTemplateColumns: "0.85fr 1.15fr", gap: "1.35rem" }}>
          <form onSubmit={addExpense} className="admin-card" style={{ display: "grid", gap: "0.8rem", alignSelf: "start" }}>
            <h3 className="serif" style={{ margin: 0 }}>Record Expense</h3>
            <input required className="input" placeholder="Expense Title" value={expenseForm.title} onChange={(e) => setExpenseForm({ ...expenseForm, title: e.target.value })} />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.6rem" }}>
              <select className="select" value={expenseForm.category} onChange={(e) => setExpenseForm({ ...expenseForm, category: e.target.value })}>
                <option value="procurement">Procurement</option>
                <option value="packaging">Packaging</option>
                <option value="shipping">Shipping</option>
                <option value="marketing">Marketing</option>
                <option value="operations">Operations</option>
              </select>
              <input type="number" required className="input" placeholder="Amount" value={expenseForm.amount} onChange={(e) => setExpenseForm({ ...expenseForm, amount: e.target.value })} />
            </div>
            <input type="date" required className="input" value={expenseForm.expense_date} onChange={(e) => setExpenseForm({ ...expenseForm, expense_date: e.target.value })} />
            <textarea rows={2} className="textarea" placeholder="Notes" value={expenseForm.notes} onChange={(e) => setExpenseForm({ ...expenseForm, notes: e.target.value })} />
            <button type="submit" className="btn btn-primary btn-sm">Add Expense</button>
          </form>

          <div className="admin-card admin-table-wrap">
            <table className="admin-table">
              <thead><tr><th>Date</th><th>Title</th><th>Category</th><th>Amount</th><th></th></tr></thead>
              <tbody>
                {expenses.map((ex) => (
                  <tr key={ex.id}>
                    <td>{ex.expense_date}</td>
                    <td><strong>{ex.title}</strong></td>
                    <td><span className="badge badge-gold">{ex.category}</span></td>
                    <td><strong>{formatPrice(ex.amount)}</strong></td>
                    <td><button className="btn btn-ghost btn-sm" onClick={() => adminApi.deleteExpense(ex.id).then(loadAll)}><Trash2 size={14} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "inbox" && (
        <div className="admin-card admin-table-wrap">
          <table className="admin-table">
            <thead><tr><th>Date</th><th>From</th><th>Subject &amp; Message</th><th>Status</th></tr></thead>
            <tbody>
              {messages.map((m) => (
                <tr key={m.id}>
                  <td>{new Date(m.created_at).toLocaleDateString()}</td>
                  <td><strong>{m.name}</strong><div><small>{m.email} {m.mobile}</small></div></td>
                  <td><strong>{m.subject || "Inquiry"}</strong><div>{m.message}</div></td>
                  <td>
                    <button
                      className={`badge ${m.is_resolved ? "badge-success" : "badge-warning"}`}
                      style={{ border: "none", cursor: "pointer" }}
                      onClick={() => adminApi.resolveContactMessage(m.id).then(loadAll)}
                    >
                      {m.is_resolved ? "Resolved" : "Open"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
