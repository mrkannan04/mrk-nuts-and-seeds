import React, { useEffect, useState } from "react";
import { AlertTriangle, History, Sliders, X } from "lucide-react";
import { adminApi } from "../../services/api";
import { useStore } from "../../context/StoreContext";

export default function AdminInventoryPage() {
  const { formatPrice, showToast } = useStore();
  const [tab, setTab] = useState("stock");
  const [items, setItems] = useState([]);
  const [movements, setMovements] = useState([]);
  const [lowOnly, setLowOnly] = useState(false);
  const [search, setSearch] = useState("");
  const [adjustTarget, setAdjustTarget] = useState(null);
  const [adjustForm, setAdjustForm] = useState({ adjustment_type: "add", quantity: 10, reason: "Fresh batch restock" });

  const loadData = async () => {
    const [inv, mov] = await Promise.all([
      adminApi.listInventory({ low_stock_only: lowOnly, search }),
      adminApi.listMovements({ limit: 100 }),
    ]);
    setItems(inv);
    setMovements(mov);
  };

  useEffect(() => {
    loadData();
  }, [lowOnly, search]);

  const handleAdjust = async (e) => {
    e.preventDefault();
    try {
      await adminApi.adjustInventory({
        variant_id: adjustTarget.variant_id,
        adjustment_type: adjustForm.adjustment_type,
        quantity: Number(adjustForm.quantity),
        reason: adjustForm.reason,
      });
      showToast("Inventory adjusted and logged");
      setAdjustTarget(null);
      loadData();
    } catch (err) {
      showToast(err.response?.data?.detail || "Adjustment failed", "error");
    }
  };

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Inventory Management</h1>
          <p>Variant-level stock tracking, low-stock alerts, and full movement history.</p>
        </div>
        <div className="admin-tabs" style={{ margin: 0 }}>
          <button className={`cat-pill ${tab === "stock" ? "active" : ""}`} onClick={() => setTab("stock")}>
            Stock Levels
          </button>
          <button className={`cat-pill ${tab === "history" ? "active" : ""}`} onClick={() => setTab("history")}>
            <History size={14} /> Movement History
          </button>
        </div>
      </div>

      {tab === "stock" ? (
        <div className="admin-card">
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.85rem", marginBottom: "1rem", alignItems: "center" }}>
            <input
              className="input"
              style={{ maxWidth: "300px" }}
              placeholder="Search SKU or product..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <label style={{ display: "inline-flex", alignItems: "center", gap: "0.45rem", fontWeight: 600, fontSize: "0.86rem" }}>
              <input type="checkbox" checked={lowOnly} onChange={(e) => setLowOnly(e.target.checked)} />
              <AlertTriangle size={15} color="var(--warning-600)" /> Show Low Stock Only
            </label>
          </div>

          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Weight</th>
                  <th>SKU</th>
                  <th>Price</th>
                  <th>Stock</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {items.map((it) => (
                  <tr key={it.variant_id}>
                    <td><strong>{it.product_name}</strong></td>
                    <td>{it.weight_label}</td>
                    <td><code>{it.sku}</code></td>
                    <td>{formatPrice(it.final_price)}</td>
                    <td><strong>{it.stock_quantity}</strong> <small>(min {it.low_stock_threshold})</small></td>
                    <td>
                      <span className={`badge ${it.is_out_of_stock ? "badge-danger" : it.is_low_stock ? "badge-warning" : "badge-success"}`}>
                        {it.is_out_of_stock ? "Out of Stock" : it.is_low_stock ? "Low Stock" : "Healthy"}
                      </span>
                    </td>
                    <td>
                      <button
                        className="btn btn-outline btn-sm"
                        onClick={() => {
                          setAdjustTarget(it);
                          setAdjustForm({ adjustment_type: "add", quantity: 10, reason: "Fresh batch restock" });
                        }}
                      >
                        <Sliders size={14} /> Adjust
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="admin-card admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Product</th>
                <th>SKU</th>
                <th>Type</th>
                <th>Change</th>
                <th>Prev → New</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {movements.map((m) => (
                <tr key={m.id}>
                  <td>{new Date(m.created_at).toLocaleString()}</td>
                  <td>{m.product_name} ({m.weight_label})</td>
                  <td><code>{m.sku}</code></td>
                  <td><span className="badge badge-gold">{m.movement_type}</span></td>
                  <td style={{ fontWeight: 700, color: m.quantity_change >= 0 ? "var(--success-600)" : "var(--danger-600)" }}>
                    {m.quantity_change >= 0 ? `+${m.quantity_change}` : m.quantity_change}
                  </td>
                  <td>{m.previous_quantity} → {m.new_quantity}</td>
                  <td>{m.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {adjustTarget && (
        <div className="admin-modal-backdrop" onClick={() => setAdjustTarget(null)}>
          <div className="admin-modal" style={{ maxWidth: "460px" }} onClick={(e) => e.stopPropagation()}>
            <div className="admin-modal-head">
              <h3>Adjust Stock: {adjustTarget.product_name} ({adjustTarget.weight_label})</h3>
              <button className="info-close-btn" onClick={() => setAdjustTarget(null)}><X size={16} /></button>
            </div>
            <form onSubmit={handleAdjust} className="admin-modal-body">
              <div>Current Stock: <strong>{adjustTarget.stock_quantity}</strong></div>
              <div className="form-field">
                <label className="form-label">Adjustment Type</label>
                <select className="select" value={adjustForm.adjustment_type} onChange={(e) => setAdjustForm({ ...adjustForm, adjustment_type: e.target.value })}>
                  <option value="add">Add Stock (+)</option>
                  <option value="remove">Remove Stock (-)</option>
                  <option value="set">Set Exact Stock (=)</option>
                </select>
              </div>
              <div className="form-field">
                <label className="form-label">Quantity</label>
                <input type="number" min="0" required className="input" value={adjustForm.quantity} onChange={(e) => setAdjustForm({ ...adjustForm, quantity: e.target.value })} />
              </div>
              <div className="form-field">
                <label className="form-label">Reason *</label>
                <input required className="input" value={adjustForm.reason} onChange={(e) => setAdjustForm({ ...adjustForm, reason: e.target.value })} />
              </div>
              <button type="submit" className="btn btn-primary">Apply Stock Adjustment</button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
