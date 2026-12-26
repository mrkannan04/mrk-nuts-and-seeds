"""Analytics, reporting, and Excel/CSV export service."""
import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Tuple

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy.orm import Session

from app.models.invoice import Invoice
from app.models.marketing import Expense
from app.models.order import Customer, Order, OrderItem
from app.models.product import Product, ProductVariant

NON_CANCELLED_EXCLUDE = "Cancelled"


def get_dashboard_overview(db: Session) -> Dict[str, Any]:
    orders = db.query(Order).order_by(Order.created_at.desc()).all()
    active_orders = [o for o in orders if o.status != NON_CANCELLED_EXCLUDE]

    total_orders = len(orders)
    total_sales = round(sum(float(o.grand_total) for o in active_orders), 2)
    total_customers = db.query(Customer).count()
    total_products = db.query(Product).count()
    pending_orders = sum(1 for o in orders if o.status == "Pending")

    variants = db.query(ProductVariant).filter(ProductVariant.is_active == True).all()
    low_stock_variants = [
        {
            "variant_id": v.id,
            "product_id": v.product_id,
            "product_name": v.product.name if v.product else "",
            "weight_label": v.weight_label,
            "sku": v.sku,
            "stock_quantity": v.stock_quantity,
            "low_stock_threshold": v.low_stock_threshold,
        }
        for v in variants
        if v.stock_quantity <= v.low_stock_threshold
    ]
    low_stock_product_ids = {item["product_id"] for item in low_stock_variants}

    # Monthly sales chart (last 6 months or active months)
    monthly_map: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"sales": 0.0, "orders": 0})
    for o in active_orders:
        key = o.created_at.strftime("%Y-%m")
        monthly_map[key]["sales"] = round(monthly_map[key]["sales"] + float(o.grand_total), 2)
        monthly_map[key]["orders"] += 1

    monthly_sales = [
        {
            "month": k,
            "label": datetime.strptime(k, "%Y-%m").strftime("%b %Y"),
            "sales": v["sales"],
            "orders": v["orders"],
        }
        for k, v in sorted(monthly_map.items())[-12:]
    ]

    # Best-selling products
    prod_sales: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"units_sold": 0, "revenue": 0.0, "product_id": None})
    for o in active_orders:
        for item in o.items:
            p_key = item.product_name
            prod_sales[p_key]["product_id"] = item.product_id
            prod_sales[p_key]["units_sold"] += item.quantity
            prod_sales[p_key]["revenue"] = round(prod_sales[p_key]["revenue"] + float(item.line_total), 2)

    best_selling = sorted(
        [{"product_name": k, **v} for k, v in prod_sales.items()],
        key=lambda x: (x["units_sold"], x["revenue"]),
        reverse=True,
    )[:8]

    recent_orders = [
        {
            "id": o.id,
            "order_number": o.order_number,
            "customer_name": o.customer_name,
            "customer_mobile": o.customer_mobile,
            "grand_total": float(o.grand_total),
            "status": o.status,
            "payment_status": o.payment_status,
            "created_at": o.created_at.isoformat(),
        }
        for o in orders[:8]
    ]

    return {
        "total_orders": total_orders,
        "total_sales": total_sales,
        "total_customers": total_customers,
        "total_products": total_products,
        "pending_orders": pending_orders,
        "low_stock_products_count": len(low_stock_product_ids),
        "low_stock_variants": low_stock_variants,
        "monthly_sales": monthly_sales,
        "best_selling_products": best_selling,
        "recent_orders": recent_orders,
    }


def generate_report_data(db: Session, report_type: str) -> Tuple[str, List[str], List[List[Any]], Dict[str, Any]]:
    orders = db.query(Order).order_by(Order.created_at.desc()).all()
    active_orders = [o for o in orders if o.status != NON_CANCELLED_EXCLUDE]

    if report_type in {"daily", "weekly", "monthly", "annual"}:
        buckets: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {"orders": 0, "subtotal": 0.0, "discount": 0.0, "delivery": 0.0, "tax": 0.0, "total": 0.0}
        )
        for o in active_orders:
            dt = o.created_at
            if report_type == "daily":
                key = dt.strftime("%Y-%m-%d")
            elif report_type == "weekly":
                iso = dt.isocalendar()
                key = f"{iso.year}-W{iso.week:02d}"
            elif report_type == "monthly":
                key = dt.strftime("%Y-%m")
            else:
                key = dt.strftime("%Y")

            b = buckets[key]
            b["orders"] += 1
            b["subtotal"] += float(o.subtotal)
            b["discount"] += float(o.discount_amount)
            b["delivery"] += float(o.delivery_charge)
            b["tax"] += float(o.tax_amount)
            b["total"] += float(o.grand_total)

        headers = ["Period", "Orders", "Subtotal", "Discounts", "Delivery", "Tax", "Total Sales"]
        rows = [
            [
                k,
                v["orders"],
                round(v["subtotal"], 2),
                round(v["discount"], 2),
                round(v["delivery"], 2),
                round(v["tax"], 2),
                round(v["total"], 2),
            ]
            for k, v in sorted(buckets.items(), reverse=True)
        ]
        summary = {
            "total_periods": len(rows),
            "total_orders": sum(r[1] for r in rows),
            "total_sales": round(sum(r[6] for r in rows), 2),
        }
        return f"{report_type.title()} Sales Report", headers, rows, summary

    if report_type == "product_wise":
        prod_map: Dict[Tuple[str, str], Dict[str, Any]] = defaultdict(
            lambda: {"qty": 0, "revenue": 0.0, "cost": 0.0}
        )
        for o in active_orders:
            for item in o.items:
                key = (item.product_name, item.weight_label)
                prod_map[key]["qty"] += item.quantity
                prod_map[key]["revenue"] += float(item.line_total)
                prod_map[key]["cost"] += float(item.unit_cost or 0) * item.quantity

        headers = ["Product Name", "Weight", "Units Sold", "Revenue", "Estimated Cost", "Estimated Gross Profit"]
        rows = []
        for (name, weight), v in sorted(prod_map.items(), key=lambda x: x[1]["revenue"], reverse=True):
            profit = v["revenue"] - v["cost"]
            rows.append([name, weight, v["qty"], round(v["revenue"], 2), round(v["cost"], 2), round(profit, 2)])
        summary = {
            "total_units": sum(r[2] for r in rows),
            "total_revenue": round(sum(r[3] for r in rows), 2),
            "total_gross_profit": round(sum(r[5] for r in rows), 2),
        }
        return "Product-Wise Sales Report", headers, rows, summary

    if report_type == "customer_wise":
        customers = db.query(Customer).all()
        headers = ["Customer Name", "Mobile", "Total Orders", "Completed/Active Spend", "Last Order Date"]
        rows = []
        for c in customers:
            c_active = [o for o in c.orders if o.status != NON_CANCELLED_EXCLUDE]
            spend = round(sum(float(o.grand_total) for o in c_active), 2)
            last_dt = c.orders[0].created_at.strftime("%Y-%m-%d") if c.orders else "-"
            rows.append([c.name, c.mobile, len(c.orders), spend, last_dt])
        rows.sort(key=lambda r: r[3], reverse=True)
        summary = {"total_customers": len(rows), "total_spend": round(sum(r[3] for r in rows), 2)}
        return "Customer-Wise Purchases Report", headers, rows, summary

    if report_type == "order_status":
        status_map: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"count": 0, "amount": 0.0})
        for o in orders:
            status_map[o.status]["count"] += 1
            status_map[o.status]["amount"] += float(o.grand_total)
        headers = ["Order Status", "Order Count", "Total Amount"]
        rows = [[k, v["count"], round(v["amount"], 2)] for k, v in status_map.items()]
        summary = {"total_orders": len(orders)}
        return "Order Status Report", headers, rows, summary

    if report_type == "inventory":
        variants = db.query(ProductVariant).all()
        headers = [
            "Product",
            "Category",
            "Weight",
            "SKU",
            "Stock Qty",
            "Low Stock Threshold",
            "Status",
            "Unit Price",
            "Unit Cost",
            "Stock Retail Value",
        ]
        rows = []
        for v in variants:
            status_label = "Out of Stock" if v.stock_quantity == 0 else ("Low Stock" if v.stock_quantity <= v.low_stock_threshold else "Healthy")
            rows.append(
                [
                    v.product.name if v.product else "",
                    v.product.category.name if v.product and v.product.category else "",
                    v.weight_label,
                    v.sku,
                    v.stock_quantity,
                    v.low_stock_threshold,
                    status_label,
                    round(float(v.price), 2),
                    round(float(v.cost_price or 0), 2),
                    round(float(v.price) * v.stock_quantity, 2),
                ]
            )
        summary = {
            "total_variants": len(rows),
            "low_or_out": sum(1 for r in rows if r[6] != "Healthy"),
            "total_stock_value": round(sum(r[9] for r in rows), 2),
        }
        return "Inventory Report", headers, rows, summary

    if report_type == "expenses":
        expenses = db.query(Expense).order_by(Expense.expense_date.desc()).all()
        headers = ["Date", "Title", "Category", "Amount", "Notes"]
        rows = [[e.expense_date.isoformat(), e.title, e.category, round(float(e.amount), 2), e.notes or ""] for e in expenses]
        summary = {"total_expenses": round(sum(r[3] for r in rows), 2), "count": len(rows)}
        return "Expenses Report", headers, rows, summary

    if report_type == "profit_estimate":
        revenue = sum(float(o.subtotal) - float(o.discount_amount) for o in active_orders)
        cogs = sum(
            float(item.unit_cost or 0) * item.quantity
            for o in active_orders
            for item in o.items
        )
        expenses = sum(float(e.amount) for e in db.query(Expense).all())
        gross_profit = revenue - cogs
        net_profit = gross_profit - expenses
        headers = ["Metric", "Amount"]
        rows = [
            ["Net Product Revenue (Subtotal - Discounts)", round(revenue, 2)],
            ["Estimated Cost of Goods Sold (COGS)", round(cogs, 2)],
            ["Gross Profit", round(gross_profit, 2)],
            ["Recorded Operating Expenses", round(expenses, 2)],
            ["Estimated Net Profit", round(net_profit, 2)],
        ]
        summary = {
            "net_revenue": round(revenue, 2),
            "cogs": round(cogs, 2),
            "gross_profit": round(gross_profit, 2),
            "expenses": round(expenses, 2),
            "net_profit": round(net_profit, 2),
        }
        return "Profit & Margin Estimate Report", headers, rows, summary

    if report_type == "invoices":
        invoices = db.query(Invoice).order_by(Invoice.invoice_date.desc()).all()
        headers = [
            "Invoice Number",
            "Order Number",
            "Invoice Date",
            "Customer",
            "Mobile",
            "Subtotal",
            "Discount",
            "Delivery",
            "Tax",
            "Grand Total",
            "Payment Status",
        ]
        rows = [
            [
                inv.invoice_number,
                inv.order.order_number if inv.order else "",
                inv.invoice_date.strftime("%Y-%m-%d"),
                inv.customer_name,
                inv.customer_mobile,
                round(float(inv.subtotal), 2),
                round(float(inv.discount_amount), 2),
                round(float(inv.delivery_charge), 2),
                round(float(inv.tax_amount), 2),
                round(float(inv.grand_total), 2),
                inv.payment_status,
            ]
            for inv in invoices
        ]
        summary = {"total_invoices": len(rows), "total_billed": round(sum(r[9] for r in rows), 2)}
        return "Invoices Report", headers, rows, summary

    raise ValueError(f"Unsupported report type: {report_type}")


def export_csv_bytes(headers: List[str], rows: List[List[Any]]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def export_excel_bytes(title: str, headers: List[str], rows: List[List[Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]

    header_fill = PatternFill(start_color="1B3B2B", end_color="1B3B2B", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append([title])
    ws["A1"].font = Font(bold=True, size=14, color="1B3B2B")
    ws.append([])
    ws.append(headers)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for row in rows:
        ws.append(row)

    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 42)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
