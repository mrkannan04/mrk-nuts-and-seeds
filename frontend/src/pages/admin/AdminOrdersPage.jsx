import React, { useEffect, useState } from "react";
import { CheckCircle2, Eye, FileText, X } from "lucide-react";
import { adminApi, triggerBlobDownload } from "../../services/api";
import { useStore } from "../../context/StoreContext";

const STATUSES = ["All", "Pending", "Confirmed", "Processing", "Ready", "Shipped", "Delivered", "Cancelled"];

export default function AdminOrdersPage() {
  const { formatPrice, showToast } = useStore();
  const [orders, setOrders] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [statusNote, setStatusNote] = useState("");

  const loadOrders = async () => {
    const params = {};
    if (search.trim()) params.search = search.trim();
    if (statusFilter !== "All") params.status = statusFilter;
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    const data = await adminApi.listOrders(params);
    setOrders(data);
    if (selectedOrder) {
      const updated = data.find((o) => o.id === selectedOrder.id);
      if (updated) setSelectedOrder(updated);
    }
  };

  useEffect(() => {
    loadOrders();
  }, [search, statusFilter, dateFrom, dateTo]);

  const handleStatusChange = async (orderId, newStatus) => {
    try {
      const updated = await adminApi.updateOrderStatus(orderId, {
        status: newStatus,
        note: statusNote.trim() || `Status updated to ${newStatus}`,
      });
      setSelectedOrder(updated);
      setStatusNote("");
      showToast(`Order ${updated.order_number} marked as ${newStatus}`);
      loadOrders();
    } catch (err) {
      showToast(err.response?.data?.detail || "Status transition failed", "error");
    }
  };

  const handlePaymentChange = async (orderId, paymentStatus) => {
    try {
      const updated = await adminApi.updateOrderPayment(orderId, { payment_status: paymentStatus });
      setSelectedOrder(updated);
      showToast(`Payment status updated to ${paymentStatus}`);
      loadOrders();
    } catch (err) {
      showToast(err.response?.data?.detail || "Payment update failed", "error");
    }
  };

  const handleDownloadInvoice = async (order) => {
    try {
      const blob = await adminApi.downloadInvoicePdf(order.id);
      triggerBlobDownload(blob, `${order.invoice_number || order.order_number}.pdf`);
      showToast("Invoice PDF downloaded");
      loadOrders();
    } catch {
      showToast("Could not generate invoice PDF", "error");
    }
  };

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Order Management</h1>
          <p>Confirm pending WhatsApp orders, update fulfillment status, and manage payments.</p>
        </div>
      </div>

      <div className="admin-card">
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem", alignItems: "center" }}>
          <input
            className="input"
            style={{ maxWidth: "260px" }}
            placeholder="Search Order #, Name, Mobile..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select className="select" style={{ maxWidth: "170px" }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <input type="date" className="input" style={{ maxWidth: "160px" }} value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          <input type="date" className="input" style={{ maxWidth: "160px" }} value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
        </div>

        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Order ID</th>
                <th>Customer</th>
                <th>Date</th>
                <th>Items</th>
                <th>Total</th>
                <th>Order Status</th>
                <th>Payment</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id}>
                  <td><strong>{o.order_number}</strong></td>
                  <td>
                    <div>{o.customer_name}</div>
                    <small style={{ color: "var(--ink-500)" }}>{o.customer_mobile}</small>
                  </td>
                  <td>{new Date(o.created_at).toLocaleDateString()}</td>
                  <td>{o.items.length} item(s)</td>
                  <td><strong>{formatPrice(o.grand_total)}</strong></td>
                  <td>
                    <span className={`badge ${o.status === "Pending" ? "badge-warning" : o.status === "Cancelled" ? "badge-danger" : "badge-success"}`}>
                      {o.status}
                    </span>
                  </td>
                  <td><span className={`badge ${o.payment_status === "Paid" ? "badge-success" : "badge-gold"}`}>{o.payment_status}</span></td>
                  <td>
                    <div style={{ display: "flex", gap: "0.4rem" }}>
                      {o.status === "Pending" && (
                        <button className="btn btn-primary btn-sm" onClick={() => handleStatusChange(o.id, "Confirmed")}>
                          <CheckCircle2 size={14} /> Confirm
                        </button>
                      )}
                      <button className="btn btn-ghost btn-sm" onClick={() => setSelectedOrder(o)}>
                        <Eye size={14} /> View
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Order Detail Modal */}
      {selectedOrder && (
        <div className="admin-modal-backdrop" onClick={() => setSelectedOrder(null)}>
          <div className="admin-modal" onClick={(e) => e.stopPropagation()}>
            <div className="admin-modal-head">
              <h3>Order {selectedOrder.order_number}</h3>
              <button className="info-close-btn" onClick={() => setSelectedOrder(null)}><X size={16} /></button>
            </div>
            <div className="admin-modal-body">
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem", background: "var(--bg-cream)", padding: "1rem", borderRadius: "10px" }}>
                <div>
                  <strong>Customer</strong>
                  <div>{selectedOrder.customer_name} ({selectedOrder.customer_mobile})</div>
                  <div style={{ fontSize: "0.84rem", color: "var(--ink-600)", marginTop: "0.25rem" }}>
                    {selectedOrder.delivery_address}
                  </div>
                  {selectedOrder.notes && <small>Note: {selectedOrder.notes}</small>}
                </div>
                <div>
                  <strong>Stock &amp; Payment</strong>
                  <div>Stock Policy Status: {selectedOrder.stock_deducted ? "Deducted" : "Not Deducted"}</div>
                  <div style={{ marginTop: "0.45rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <span>Payment:</span>
                    <select
                      className="select"
                      style={{ maxWidth: "150px", padding: "0.3rem 0.5rem" }}
                      value={selectedOrder.payment_status}
                      onChange={(e) => handlePaymentChange(selectedOrder.id, e.target.value)}
                    >
                      {["Unpaid", "Paid", "Partial", "Refunded"].map((ps) => <option key={ps} value={ps}>{ps}</option>)}
                    </select>
                  </div>
                </div>
              </div>

              <table className="admin-table">
                <thead>
                  <tr><th>Product</th><th>Weight</th><th>Qty</th><th>Unit Price</th><th>Line Total</th></tr>
                </thead>
                <tbody>
                  {selectedOrder.items.map((it) => (
                    <tr key={it.id}>
                      <td>{it.product_name}</td>
                      <td>{it.weight_label}</td>
                      <td>{it.quantity}</td>
                      <td>{formatPrice(it.unit_price)}</td>
                      <td><strong>{formatPrice(it.line_total)}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
                <div style={{ fontSize: "0.88rem" }}>
                  Subtotal: {formatPrice(selectedOrder.subtotal)} | Discount: -{formatPrice(selectedOrder.discount_amount)} | Delivery: {formatPrice(selectedOrder.delivery_charge)} | Tax: {formatPrice(selectedOrder.tax_amount)} | <strong>Grand Total: {formatPrice(selectedOrder.grand_total)}</strong>
                </div>
                <button className="btn btn-outline btn-sm" onClick={() => handleDownloadInvoice(selectedOrder)}>
                  <FileText size={15} /> Download Invoice PDF
                </button>
              </div>

              <div style={{ borderTop: "1px solid var(--border-warm)", paddingTop: "0.9rem" }}>
                <label className="form-label">Update Order Status (Current: {selectedOrder.status})</label>
                <input
                  className="input"
                  placeholder="Optional status note..."
                  value={statusNote}
                  onChange={(e) => setStatusNote(e.target.value)}
                  style={{ margin: "0.4rem 0 0.65rem" }}
                />
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
                  {STATUSES.filter((s) => s !== "All").map((s) => (
                    <button
                      key={s}
                      type="button"
                      className={`btn btn-sm ${selectedOrder.status === s ? "btn-primary" : s === "Cancelled" ? "btn-ghost" : "btn-outline"}`}
                      disabled={selectedOrder.status === s || selectedOrder.status === "Cancelled"}
                      onClick={() => handleStatusChange(selectedOrder.id, s)}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <strong>Order Status History</strong>
                <ul style={{ margin: "0.4rem 0 0", paddingLeft: "1.1rem", fontSize: "0.82rem", color: "var(--ink-600)" }}>
                  {selectedOrder.status_history.map((h) => (
                    <li key={h.id}>
                      <strong>{h.new_status}</strong> ({new Date(h.created_at).toLocaleString()}) — {h.note}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
