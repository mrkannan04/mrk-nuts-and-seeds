import React, { useEffect, useState } from "react";
import { Download, Eye, FileSpreadsheet, Printer, RefreshCw, X } from "lucide-react";
import { adminApi, triggerBlobDownload } from "../../services/api";
import { useStore } from "../../context/StoreContext";

export default function AdminInvoicesPage() {
  const { formatPrice, showToast } = useStore();
  const [invoices, setInvoices] = useState([]);
  const [orders, setOrders] = useState([]);
  const [previewData, setPreviewData] = useState(null);

  const loadData = async () => {
    const [invs, ords] = await Promise.all([adminApi.listInvoices(), adminApi.listOrders()]);
    setInvoices(invs);
    setOrders(ords);
  };

  useEffect(() => {
    loadData();
  }, []);

  const handlePreview = async (orderId) => {
    const data = await adminApi.previewInvoice(orderId);
    setPreviewData(data);
    loadData();
  };

  const handleRegenerate = async (orderId) => {
    await adminApi.generateInvoice(orderId, true);
    showToast("Invoice PDF regenerated with latest details");
    loadData();
    if (previewData?.order?.id === orderId) {
      handlePreview(orderId);
    }
  };

  const handleDownloadPdf = async (orderId, invNum) => {
    const blob = await adminApi.downloadInvoicePdf(orderId);
    triggerBlobDownload(blob, `${invNum}.pdf`);
    showToast(`Downloaded ${invNum}.pdf`);
  };

  const handleExport = async (fmt) => {
    const blob = await adminApi.exportInvoices(fmt);
    triggerBlobDownload(blob, `invoices-report.${fmt}`);
    showToast(`Exported invoices as ${fmt.toUpperCase()}`);
  };

  const ordersWithoutInvoice = orders.filter((o) => !invoices.some((inv) => inv.order_id === o.id));

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Invoice Management</h1>
          <p>Preview, print, generate/regenerate PDF invoices, and export invoice reports.</p>
        </div>
        <div style={{ display: "flex", gap: "0.55rem" }}>
          <button className="btn btn-outline btn-sm" onClick={() => handleExport("csv")}>
            <FileSpreadsheet size={15} /> Export CSV
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => handleExport("xlsx")}>
            <FileSpreadsheet size={15} /> Export Excel
          </button>
        </div>
      </div>

      {ordersWithoutInvoice.length > 0 && (
        <div className="admin-card" style={{ marginBottom: "1.35rem" }}>
          <h3 className="serif" style={{ margin: "0 0 0.65rem" }}>Orders Ready for Invoice Generation</h3>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.55rem" }}>
            {ordersWithoutInvoice.map((o) => (
              <button
                key={o.id}
                className="btn btn-ghost btn-sm"
                onClick={() => handlePreview(o.id)}
              >
                Generate for {o.order_number} ({o.customer_name})
              </button>
            ))}
          </div>
        </div>
      )}

      <div className="admin-card admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr>
              <th>Invoice #</th>
              <th>Order ID</th>
              <th>Date</th>
              <th>Customer</th>
              <th>Total</th>
              <th>Payment</th>
              <th>Regen</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {invoices.map((inv) => (
              <tr key={inv.id}>
                <td><strong>{inv.invoice_number}</strong></td>
                <td>{inv.order_number}</td>
                <td>{new Date(inv.invoice_date).toLocaleDateString()}</td>
                <td>
                  <div>{inv.customer_name}</div>
                  <small style={{ color: "var(--ink-500)" }}>{inv.customer_mobile}</small>
                </td>
                <td><strong>{formatPrice(inv.grand_total)}</strong></td>
                <td><span className={`badge ${inv.payment_status === "Paid" ? "badge-success" : "badge-gold"}`}>{inv.payment_status}</span></td>
                <td>{inv.regenerated_count}</td>
                <td>
                  <div style={{ display: "flex", gap: "0.4rem" }}>
                    <button className="btn btn-ghost btn-sm" onClick={() => handlePreview(inv.order_id)} title="Preview & Print">
                      <Eye size={14} /> Preview
                    </button>
                    <button className="btn btn-outline btn-sm" onClick={() => handleDownloadPdf(inv.order_id, inv.invoice_number)} title="Download PDF">
                      <Download size={14} /> PDF
                    </button>
                    <button className="btn btn-ghost btn-sm" onClick={() => handleRegenerate(inv.order_id)} title="Regenerate PDF">
                      <RefreshCw size={14} />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Printable Invoice Preview Modal */}
      {previewData && (
        <div className="admin-modal-backdrop" onClick={() => setPreviewData(null)}>
          <div className="admin-modal" onClick={(e) => e.stopPropagation()}>
            <div className="admin-modal-head">
              <h3>Invoice Preview: {previewData.invoice.invoice_number}</h3>
              <div style={{ display: "flex", gap: "0.5rem" }}>
                <button className="btn btn-gold btn-sm" onClick={() => window.print()}>
                  <Printer size={14} /> Print
                </button>
                <button
                  className="btn btn-ghost btn-sm"
                  onClick={() => handleDownloadPdf(previewData.order.id, previewData.invoice.invoice_number)}
                >
                  <Download size={14} /> Download PDF
                </button>
                <button className="info-close-btn" onClick={() => setPreviewData(null)}><X size={16} /></button>
              </div>
            </div>
            <div className="admin-modal-body" id="printable-invoice">
              <div style={{ display: "flex", justifyContent: "space-between", borderBottom: "2px solid var(--gold-500)", paddingBottom: "1rem" }}>
                <div>
                  {previewData.business.logo_url && (
                    <img src={previewData.business.logo_url} alt="" style={{ width: "48px", height: "48px", borderRadius: "50%", marginBottom: "0.4rem" }} />
                  )}
                  <h2 className="serif" style={{ margin: 0, color: "var(--forest-900)" }}>{previewData.business.brand_name}</h2>
                  <div style={{ fontSize: "0.82rem", color: "var(--gold-600)", fontWeight: 600 }}>{previewData.business.tagline}</div>
                  <div style={{ fontSize: "0.8rem", color: "var(--ink-600)", marginTop: "0.3rem" }}>
                    {previewData.business.address}<br />
                    {previewData.business.phone_number} • {previewData.business.email}
                    {previewData.business.gst_number && <><br />{previewData.business.tax_label} Reg: {previewData.business.gst_number}</>}
                  </div>
                </div>
                <div style={{ textAlign: "right", fontSize: "0.86rem" }}>
                  <div style={{ fontSize: "1.3rem", fontWeight: 700, color: "var(--forest-900)" }}>TAX INVOICE</div>
                  <div><strong>Invoice:</strong> {previewData.invoice.invoice_number}</div>
                  <div><strong>Date:</strong> {new Date(previewData.invoice.invoice_date).toLocaleDateString()}</div>
                  <div><strong>Order ID:</strong> {previewData.order.order_number}</div>
                  <div><strong>Payment:</strong> {previewData.invoice.payment_status}</div>
                </div>
              </div>

              <div style={{ background: "var(--bg-cream)", padding: "0.9rem 1rem", borderRadius: "8px", fontSize: "0.86rem" }}>
                <strong>Bill To / Delivery Address:</strong><br />
                {previewData.order.customer_name} ({previewData.order.customer_mobile})<br />
                {previewData.order.delivery_address}
              </div>

              <table className="admin-table">
                <thead>
                  <tr><th>#</th><th>Product</th><th>Weight</th><th>Qty</th><th>Unit Price</th><th>Total</th></tr>
                </thead>
                <tbody>
                  {previewData.order.items.map((it, i) => (
                    <tr key={it.id}>
                      <td>{i + 1}</td>
                      <td>{it.product_name}</td>
                      <td>{it.weight_label}</td>
                      <td>{it.quantity}</td>
                      <td>{formatPrice(it.unit_price)}</td>
                      <td><strong>{formatPrice(it.line_total)}</strong></td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div style={{ marginLeft: "auto", width: "260px", fontSize: "0.88rem", display: "grid", gap: "0.3rem" }}>
                <div style={{ display: "flex", justifyContent: "space-between" }}><span>Subtotal</span><span>{formatPrice(previewData.order.subtotal)}</span></div>
                {previewData.order.discount_amount > 0 && (
                  <div style={{ display: "flex", justifyContent: "space-between", color: "var(--success-600)" }}>
                    <span>Discount</span><span>-{formatPrice(previewData.order.discount_amount)}</span>
                  </div>
                )}
                <div style={{ display: "flex", justifyContent: "space-between" }}><span>Delivery</span><span>{formatPrice(previewData.order.delivery_charge)}</span></div>
                <div style={{ display: "flex", justifyContent: "space-between" }}>
                  <span>{previewData.business.tax_label} ({previewData.invoice.tax_rate}%)</span>
                  <span>{formatPrice(previewData.order.tax_amount)}</span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", borderTop: "2px solid var(--forest-800)", paddingTop: "0.4rem", fontWeight: 700, fontSize: "1.05rem", color: "var(--forest-900)" }}>
                  <span>Grand Total</span><span>{formatPrice(previewData.order.grand_total)}</span>
                </div>
              </div>

              <p style={{ textAlign: "center", fontSize: "0.8rem", color: "var(--ink-500)", margin: "0.5rem 0 0" }}>
                {previewData.business.invoice_footer_note}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
