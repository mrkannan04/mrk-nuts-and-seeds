import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useStore } from "../../context/StoreContext";

export default function AdminLoginPage() {
  const { login } = useAuth();
  const { settings, showToast } = useStore();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email, password);
      showToast("Signed in to Admin Console");
      navigate("/admin");
    } catch (err) {
      setError(err.response?.data?.detail || "Invalid administrator credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        background: "radial-gradient(circle at top, #f3ead8 0%, var(--bg-cream) 70%)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "1.5rem",
      }}
    >
      <div
        style={{
          width: "min(440px, 100%)",
          background: "var(--bg-ivory)",
          border: "1.5px solid var(--gold-500)",
          borderRadius: "20px",
          padding: "2.25rem",
          boxShadow: "var(--shadow-popover)",
        }}
      >
        <div style={{ textAlign: "center", marginBottom: "1.5rem" }}>
          <img
            src={settings.logo_url || "/images/brand-logo.png"}
            alt={settings.brand_name}
            style={{ width: "64px", height: "64px", borderRadius: "50%", margin: "0 auto 0.85rem", border: "2px solid var(--gold-500)" }}
          />
          <span className="badge badge-forest"><ShieldCheck size={13} /> Secure Admin Portal</span>
          <h1 className="serif" style={{ margin: "0.65rem 0 0.2rem", fontSize: "1.85rem", color: "var(--forest-900)" }}>
            {settings.brand_name}
          </h1>
          <p style={{ margin: 0, color: "var(--ink-500)", fontSize: "0.86rem" }}>
            Sign in to manage products, inventory, orders &amp; invoices
          </p>
        </div>

        {error && (
          <div
            style={{
              background: "var(--danger-bg)",
              color: "var(--danger-600)",
              padding: "0.7rem 0.9rem",
              borderRadius: "8px",
              fontSize: "0.85rem",
              fontWeight: 600,
              marginBottom: "1rem",
            }}
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "grid", gap: "1rem" }}>
          <div className="form-field">
            <label className="form-label">Admin Email</label>
            <input
              type="email"
              required
              className="input"
              placeholder="admin@misternutsandseeds.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label className="form-label">Password</label>
            <input
              type="password"
              required
              className="input"
              placeholder="Enter administrator password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={loading}>
            <Lock size={16} /> {loading ? "Authenticating..." : "Sign In to Dashboard"}
          </button>
        </form>

        <div style={{ textAlign: "center", marginTop: "1.25rem", fontSize: "0.84rem" }}>
          <Link to="/" style={{ color: "var(--forest-800)", fontWeight: 600 }}>
            ← Return to Customer Storefront
          </Link>
        </div>
      </div>
    </div>
  );
}
