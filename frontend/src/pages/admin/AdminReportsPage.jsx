import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { adminApi, triggerBlobDownload } from "../../services/api";
import { useStore } from "../../context/StoreContext";

const REPORT_TYPES = [
  ["daily", "Daily Sales"],
  ["weekly", "Weekly Sales"],
  ["monthly", "Monthly Sales"],
  ["annual", "Annual Sales"],
  ["product_wise", "Product-Wise Sales"],
  ["customer_wise", "Customer Purchases"],
  ["order_status", "Order Status"],
  ["inventory", "Inventory Valuation"],
  ["expenses", "Expenses"],
  ["profit_estimate", "Profit Estimates"],
];

export default function AdminReportsPage() {
  const { showToast } = useStore();
  const [activeType, setActiveType] = useState("monthly");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    adminApi
      .getReport(activeType)
      .then(setReport)
      .finally(() => setLoading(false));
  }, [activeType]);

  const handleExport = async (fmt) => {
    const blob = await adminApi.exportReport(activeType, fmt);
    triggerBlobDownload(blob, `mrk-${activeType}-report.${fmt}`);
    showToast(`Downloaded ${activeType} report (.${fmt})`);
  };

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Business Reports &amp; Analytics</h1>
          <p>Sales trends, inventory valuation, expenses, profit margins, and one-click Excel/CSV exports.</p>
        </div>
        <div style={{ display: "flex", gap: "0.55rem" }}>
          <button className="btn btn-outline btn-sm" onClick={() => handleExport("csv")}>
            <Download size={14} /> Export CSV
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => handleExport("xlsx")}>
            <FileSpreadsheet size={14} /> Export Excel (.xlsx)
          </button>
        </div>
      </div>

      <div className="admin-tabs">
        {REPORT_TYPES.map(([key, label]) => (
          <button
            key={key}
            className={`cat-pill ${activeType === key ? "active" : ""}`}
            onClick={() => setActiveType(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {loading || !report ? (
        <div className="admin-card">Generating report...</div>
      ) : (
        <div className="admin-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem", marginBottom: "1rem" }}>
            <h2 className="serif" style={{ margin: 0, color: "var(--forest-900)" }}>{report.title}</h2>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.6rem" }}>
              {Object.entries(report.summary || {}).map(([k, v]) => (
                <span key={k} className="badge badge-gold">
                  {k.replace(/_/g, " ")}: {typeof v === "number" ? v.toLocaleString("en-IN") : v}
                </span>
              ))}
            </div>
          </div>

          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  {report.headers.map((h, i) => <th key={i}>{h}</th>)}
                </tr>
              </thead>
              <tbody>
                {report.rows.length === 0 ? (
                  <tr><td colSpan={report.headers.length}>No records found for this report.</td></tr>
                ) : (
                  report.rows.map((row, rIdx) => (
                    <tr key={rIdx}>
                      {row.map((cell, cIdx) => (
                        <td key={cIdx}>{typeof cell === "number" ? cell.toLocaleString("en-IN") : cell}</td>
                      ))}
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
