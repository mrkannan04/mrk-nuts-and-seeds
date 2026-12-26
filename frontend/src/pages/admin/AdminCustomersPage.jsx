import React, { useEffect, useState } from "react";
import { Eye, FileText, X } from "lucide-react";
import { adminApi, triggerBlobDownload } from "../../services/api";
import { useStore } from "../../context/StoreContext";

export default function AdminCustomersPage() {
  const { formatPrice, showToast } = useStore();
  const [customers, setCustomers] = useState([]);
  const [search, setSearch] = useState("");
  const [detail, setDetail] = useState(null);

  useEffect(() => {
    adminApi.listCustomers({ search }).then(setCustomers);
  }, [search]);

  const openCustomer = async (id) => {
    const data = await adminApi.getCustomer(id);
    setDetail(data);
  };

  const handleDownloadInvoice = async (orderId, orderNum) => {
    try {
      const blob = await adminApi.downloadInvoicePdf(orderId);
      triggerBlobDownload(blob, `Invoice-${orderNum}.pdf`);
      showToast("Customer invoice PDF downloaded");
    } catch {
      showToast("Could not generate PDF", "error");
    }
  };

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Customer Directory</h1>
          <p>View customer contact info, purchase history, lifetime spend, and generate invoices.</p>
        </div>
      </div>

      <div className="admin-card">
        <input
          className="input"
          style={{ maxWidth: "320px", marginBottom: "1rem" }}
          placeholder="Search customer name or mobile..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />

        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Customer</th>
                <th>Mobile</th>
                <th>Address</th>
                <th>Total Orders</th>
                <th>Total Spent</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {customers.map((c) => (
                <tr key={c.id}>
                  <td><strong>{c.name}</strong></td>
                  <td>{c.mobile}</td>
                  <td style={{ maxWidth: "260px" }}>{c.default_address || "—"}</td>
                  <td>{c.total_orders}</td>
                  <td><strong>{formatPrice(c.total_spent)}</strong></td>
                  <td>
                    <button className="btn btn-outline btn-sm" onClick={() => openCustomer(c.id)}>
                      <Eye size={14} /> History
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {detail && (
        <div className="admin-modal-backdrop" onClick={() => setDetail(null)}>
          <div className="admin-modal" onClick={(e) => e.stopPropagation()}>
            <div className="admin-modal-head">
              <h3>{detail.customer.name} — Purchase History</h3>
              <button className="info-close-btn" onClick={() => setDetail(null)}><X size={16} /></button>
            </div>
            <div className="admin-modal-body">
              <div style={{ background: "var(--bg-cream)", padding: "0.9rem 1rem", borderRadius: "10px", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "1rem" }}>
                <div>
                  <div><strong>Mobile:</strong> {detail.customer.mobile}</div>
                  <div><strong>Address:</strong> {detail.customer.default_address}</div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <div><strong>Total Orders:</strong> {detail.customer.total_orders}</div>
                  <div><strong>Lifetime Value:</strong> {formatPrice(detail.customer.total_spent)}</div>
                </div>
              </div>

              {detail.orders.map((o) => (
                <div key={o.id} style={{ border: "1px solid var(--border-warm)", borderRadius: "10px", padding: "0.9rem" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.5rem" }}>
                    <div>
                      <strong>{o.order_number}</strong> • {new Date(o.created_at).toLocaleDateString()} •{" "}
                      <span className="badge badge-gold">{o.status}</span>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                      <strong>{formatPrice(o.grand_total)}</strong>
                      <button className="btn btn-outline btn-sm" onClick={() => handleDownloadInvoice(o.id, o.order_number)}>
                        <FileText size={14} /> Invoice PDF
                      </button>
                    </div>
                  </div>
                  <div style={{ fontSize: "0.82rem", color: "var(--ink-600)" }}>
                    {o.items.map((i) => `${i.product_name} (${i.weight_label}) × ${i.quantity}`).join(", ")}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
