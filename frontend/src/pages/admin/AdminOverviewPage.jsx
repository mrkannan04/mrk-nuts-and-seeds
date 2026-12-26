import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Clock,
  IndianRupee,
  Package,
  ShoppingBag,
  TrendingUp,
  Users,
} from "lucide-react";
import { adminApi } from "../../services/api";
import { useStore } from "../../context/StoreContext";

export default function AdminOverviewPage() {
  const { formatPrice } = useStore();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi
      .getOverview()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p>Loading live dashboard metrics...</p>;
  if (!data) return <p>Unable to load overview data.</p>;

  const maxSale = Math.max(...(data.monthly_sales || []).map((m) => m.sales), 100);

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Dashboard Overview</h1>
          <p>Live store performance, order fulfillment, and stock health from PostgreSQL.</p>
        </div>
        <div style={{ display: "flex", gap: "0.6rem" }}>
          <Link to="/admin/orders" className="btn btn-primary btn-sm">Manage Orders</Link>
          <Link to="/admin/reports" className="btn btn-outline btn-sm">View Reports</Link>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="admin-kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label"><span>Total Sales</span><IndianRupee size={16} /></div>
          <div className="kpi-value">{formatPrice(data.total_sales)}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label"><span>Total Orders</span><ShoppingBag size={16} /></div>
          <div className="kpi-value">{data.total_orders}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label"><span>Pending Orders</span><Clock size={16} color="var(--warning-600)" /></div>
          <div className="kpi-value" style={{ color: data.pending_orders > 0 ? "var(--warning-600)" : undefined }}>
            {data.pending_orders}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label"><span>Total Customers</span><Users size={16} /></div>
          <div className="kpi-value">{data.total_customers}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label"><span>Total Products</span><Package size={16} /></div>
          <div className="kpi-value">{data.total_products}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label"><span>Low-Stock Products</span><AlertTriangle size={16} color="var(--danger-600)" /></div>
          <div className="kpi-value" style={{ color: data.low_stock_products_count > 0 ? "var(--danger-600)" : undefined }}>
            {data.low_stock_products_count}
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.35fr 0.65fr", gap: "1.35rem", marginBottom: "1.35rem" }}>
        {/* Monthly Sales SVG Chart */}
        <div className="admin-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
            <h3 className="serif" style={{ margin: 0, fontSize: "1.35rem", color: "var(--forest-900)" }}>
              <TrendingUp size={18} style={{ verticalAlign: "middle", marginRight: "6px" }} />
              Monthly Sales Revenue
            </h3>
          </div>
          {data.monthly_sales?.length === 0 ? (
            <p style={{ color: "var(--ink-500)" }}>No completed sales data recorded yet.</p>
          ) : (
            <div style={{ display: "flex", alignItems: "flex-end", gap: "1rem", height: "210px", paddingTop: "1.5rem" }}>
              {data.monthly_sales.map((m) => {
                const hPct = Math.max(8, Math.round((m.sales / maxSale) * 100));
                return (
                  <div
                    key={m.month}
                    style={{
                      flex: 1,
                      display: "flex",
                      flexDirection: "column",
                      alignItems: "center",
                      height: "100%",
                      justifyContent: "flex-end",
                      gap: "0.4rem",
                    }}
                  >
                    <small style={{ fontWeight: 700, color: "var(--forest-900)", fontSize: "0.75rem" }}>
                      {formatPrice(m.sales)}
                    </small>
                    <div
                      title={`${m.label}: ${formatPrice(m.sales)} (${m.orders} orders)`}
                      style={{
                        width: "min(48px, 85%)",
                        height: `${hPct}%`,
                        borderRadius: "8px 8px 3px 3px",
                        background: "linear-gradient(180deg, var(--gold-500), var(--forest-800))",
                      }}
                    />
                    <span style={{ fontSize: "0.76rem", color: "var(--ink-500)", fontWeight: 600 }}>
                      {m.label}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Best-Selling Products */}
        <div className="admin-card">
          <h3 className="serif" style={{ margin: "0 0 0.85rem", fontSize: "1.35rem", color: "var(--forest-900)" }}>
            Best-Selling Products
          </h3>
          {data.best_selling_products?.length === 0 ? (
            <p style={{ color: "var(--ink-500)" }}>No product sales yet.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.7rem" }}>
              {data.best_selling_products.map((bp, idx) => (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    paddingBottom: "0.55rem",
                    borderBottom: "1px solid var(--border-subtle)",
                    fontSize: "0.86rem",
                  }}
                >
                  <div>
                    <strong style={{ color: "var(--forest-900)" }}>{bp.product_name}</strong>
                    <div style={{ color: "var(--ink-500)", fontSize: "0.76rem" }}>
                      {bp.units_sold} units sold
                    </div>
                  </div>
                  <strong style={{ color: "var(--forest-800)" }}>{formatPrice(bp.revenue)}</strong>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.2fr 0.8fr", gap: "1.35rem" }}>
        {/* Recent Orders */}
        <div className="admin-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.85rem" }}>
            <h3 className="serif" style={{ margin: 0, fontSize: "1.35rem", color: "var(--forest-900)" }}>
              Recent Orders
            </h3>
            <Link to="/admin/orders" style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--forest-800)" }}>
              View All →
            </Link>
          </div>
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Order #</th>
                  <th>Customer</th>
                  <th>Total</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_orders.map((o) => (
                  <tr key={o.id}>
                    <td><strong>{o.order_number}</strong></td>
                    <td>{o.customer_name}</td>
                    <td>{formatPrice(o.grand_total)}</td>
                    <td>
                      <span
                        className={`badge ${
                          o.status === "Pending"
                            ? "badge-warning"
                            : o.status === "Cancelled"
                            ? "badge-danger"
                            : "badge-success"
                        }`}
                      >
                        {o.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Low Stock Watchlist */}
        <div className="admin-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.85rem" }}>
            <h3 className="serif" style={{ margin: 0, fontSize: "1.35rem", color: "var(--forest-900)" }}>
              Low-Stock Alerts
            </h3>
            <Link to="/admin/inventory" style={{ fontSize: "0.82rem", fontWeight: 600, color: "var(--forest-800)" }}>
              Restock →
            </Link>
          </div>
          {data.low_stock_variants?.length === 0 ? (
            <p style={{ color: "var(--success-600)", fontWeight: 600 }}>All product variants have healthy stock levels.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.65rem" }}>
              {data.low_stock_variants.map((lv) => (
                <div
                  key={lv.variant_id}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    background: "var(--warning-bg)",
                    padding: "0.6rem 0.85rem",
                    borderRadius: "8px",
                    fontSize: "0.84rem",
                  }}
                >
                  <div>
                    <strong>{lv.product_name}</strong>
                    <div style={{ fontSize: "0.75rem", color: "var(--ink-600)" }}>
                      {lv.weight_label} • SKU: {lv.sku}
                    </div>
                  </div>
                  <span className="badge badge-danger">{lv.stock_quantity} left</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
