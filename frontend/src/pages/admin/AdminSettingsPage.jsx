import React, { useEffect, useState } from "react";
import { Save, Upload } from "lucide-react";
import { adminApi } from "../../services/api";
import { useStore } from "../../context/StoreContext";
import { useAuth } from "../../context/AuthContext";

export default function AdminSettingsPage() {
  const { showToast, refreshStorefront } = useStore();
  const { admin } = useAuth();
  const [form, setForm] = useState(null);
  const [saving, setSaving] = useState(false);

  const [pwdForm, setPwdForm] = useState({ current_password: "", new_password: "" });

  useEffect(() => {
    adminApi.getSettings().then(setForm);
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await adminApi.updateSettings({
        ...form,
        delivery_charge: Number(form.delivery_charge),
        free_delivery_threshold: Number(form.free_delivery_threshold),
        tax_rate: Number(form.tax_rate),
      });
      setForm(updated);
      refreshStorefront();
      showToast("Business settings saved");
    } catch (err) {
      showToast(err.response?.data?.detail || "Could not update settings", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleLogoUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const res = await adminApi.uploadImage(file, "branding");
      setForm((prev) => ({ ...prev, logo_url: res.image_url }));
      showToast("Brand logo uploaded");
    } catch (err) {
      showToast(err.response?.data?.detail || "Logo upload failed", "error");
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    try {
      await adminApi.changePassword(pwdForm);
      setPwdForm({ current_password: "", new_password: "" });
      showToast("Administrator password updated");
    } catch (err) {
      showToast(err.response?.data?.detail || "Password update failed", "error");
    }
  };

  if (!form) return <p>Loading settings...</p>;

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Business &amp; Store Settings</h1>
          <p>Configure brand details, WhatsApp ordering number, delivery charges, taxes, and invoice defaults.</p>
        </div>
      </div>

      <form onSubmit={handleSave} className="admin-card" style={{ display: "grid", gap: "1.15rem", marginBottom: "1.5rem" }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
          <div className="form-field">
            <label className="form-label">Brand Name</label>
            <input required className="input" value={form.brand_name} onChange={(e) => setForm({ ...form, brand_name: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Tagline</label>
            <input className="input" value={form.tagline} onChange={(e) => setForm({ ...form, tagline: e.target.value })} />
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "1rem" }}>
          <img src={form.logo_url || "/images/brand-logo.png"} alt="Logo" style={{ width: "54px", height: "54px", borderRadius: "50%", border: "1.5px solid var(--gold-500)" }} />
          <label className="btn btn-outline btn-sm" style={{ cursor: "pointer" }}>
            <Upload size={14} /> Upload Brand Logo
            <input type="file" accept="image/*" hidden onChange={handleLogoUpload} />
          </label>
          <input className="input" style={{ flex: 1 }} value={form.logo_url || ""} onChange={(e) => setForm({ ...form, logo_url: e.target.value })} placeholder="Or paste Logo URL" />
        </div>

        <div className="form-field">
          <label className="form-label">Top Announcement Bar Text</label>
          <input className="input" value={form.announcement_text} onChange={(e) => setForm({ ...form, announcement_text: e.target.value })} />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "1rem" }}>
          <div className="form-field">
            <label className="form-label">WhatsApp Order Number (with country code)</label>
            <input required className="input" value={form.whatsapp_number} onChange={(e) => setForm({ ...form, whatsapp_number: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Phone Number</label>
            <input className="input" value={form.phone_number} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Business Email</label>
            <input className="input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
        </div>

        <div className="form-field">
          <label className="form-label">Business Address</label>
          <textarea rows={2} className="textarea" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem" }}>
          <div className="form-field">
            <label className="form-label">Delivery Charge</label>
            <input type="number" className="input" value={form.delivery_charge} onChange={(e) => setForm({ ...form, delivery_charge: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Free Delivery Threshold</label>
            <input type="number" className="input" value={form.free_delivery_threshold} onChange={(e) => setForm({ ...form, free_delivery_threshold: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Tax Rate (%)</label>
            <input type="number" step="0.1" className="input" value={form.tax_rate} onChange={(e) => setForm({ ...form, tax_rate: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Currency Symbol &amp; Code</label>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <input className="input" value={form.currency_symbol} onChange={(e) => setForm({ ...form, currency_symbol: e.target.value })} />
              <input className="input" value={form.currency_code} onChange={(e) => setForm({ ...form, currency_code: e.target.value })} />
            </div>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "1rem" }}>
          <div className="form-field">
            <label className="form-label">Tax Label &amp; GST/Tax ID</label>
            <div style={{ display: "flex", gap: "0.4rem" }}>
              <input className="input" style={{ maxWidth: "90px" }} value={form.tax_label} onChange={(e) => setForm({ ...form, tax_label: e.target.value })} />
              <input className="input" value={form.gst_number || ""} onChange={(e) => setForm({ ...form, gst_number: e.target.value })} />
            </div>
          </div>
          <div className="form-field">
            <label className="form-label">Invoice Number Prefix</label>
            <input className="input" value={form.invoice_prefix} onChange={(e) => setForm({ ...form, invoice_prefix: e.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-label">Stock Deduction Policy</label>
            <select className="select" value={form.stock_policy} onChange={(e) => setForm({ ...form, stock_policy: e.target.value })}>
              <option value="deduct_on_confirm">Deduct When Admin Confirms Order (Recommended)</option>
              <option value="deduct_on_create">Deduct Immediately When Order Placed</option>
            </select>
          </div>
        </div>

        <div className="form-field">
          <label className="form-label">Invoice Footer Note</label>
          <input className="input" value={form.invoice_footer_note} onChange={(e) => setForm({ ...form, invoice_footer_note: e.target.value })} />
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end" }}>
          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Save size={16} /> {saving ? "Saving..." : "Save Business Settings"}
          </button>
        </div>
      </form>

      {/* Admin Security */}
      <form onSubmit={handlePasswordChange} className="admin-card" style={{ maxWidth: "520px", display: "grid", gap: "0.85rem" }}>
        <h3 className="serif" style={{ margin: 0 }}>Account Security ({admin?.email})</h3>
        <input type="password" required className="input" placeholder="Current Password" value={pwdForm.current_password} onChange={(e) => setPwdForm({ ...pwdForm, current_password: e.target.value })} />
        <input type="password" required minLength={8} className="input" placeholder="New Password (min 8 chars)" value={pwdForm.new_password} onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })} />
        <button type="submit" className="btn btn-outline btn-sm" style={{ width: "fit-content" }}>Update Password</button>
      </form>
    </div>
  );
}
