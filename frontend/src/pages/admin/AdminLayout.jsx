import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Boxes,
  ExternalLink,
  FileText,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Menu,
  Package,
  Settings,
  ShoppingCart,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useStore } from "../../context/StoreContext";
import "./AdminLayout.css";

const NAV_ITEMS = [
  { to: "/admin", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/admin/products", label: "Products & Categories", icon: Package },
  { to: "/admin/inventory", label: "Inventory", icon: Boxes },
  { to: "/admin/orders", label: "Orders", icon: ShoppingCart },
  { to: "/admin/customers", label: "Customers", icon: Users },
  { to: "/admin/invoices", label: "Invoices", icon: FileText },
  { to: "/admin/marketing", label: "Marketing & Expenses", icon: Megaphone },
  { to: "/admin/reports", label: "Reports & Export", icon: BarChart3 },
  { to: "/admin/settings", label: "Business Settings", icon: Settings },
];

export default function AdminLayout() {
  const { admin, logout } = useAuth();
  const { settings } = useStore();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/admin/login");
  };

  return (
    <div className="admin-shell">
      <aside className={`admin-sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="admin-brand-box">
          <img
            src={settings.logo_url || "/images/brand-logo.png"}
            alt={settings.brand_name}
            className="admin-logo"
          />
          <div>
            <strong className="serif">{settings.brand_name}</strong>
            <small>Admin Control</small>
          </div>
          <button
            className="admin-close-mobile"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="admin-nav">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className="admin-nav-link"
                onClick={() => setSidebarOpen(false)}
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="admin-sidebar-foot">
          <Link to="/" className="admin-store-link" target="_blank" rel="noreferrer">
            <ExternalLink size={15} /> View Customer Store
          </Link>
          <div className="admin-user-pill">
            <div>
              <strong>{admin?.full_name}</strong>
              <small>{admin?.role?.replace("_", " ")}</small>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="admin-logout-btn"
              title="Sign out"
            >
              <LogOut size={16} />
            </button>
          </div>
        </div>
      </aside>

      <div className="admin-main-area">
        <header className="admin-topbar">
          <button
            className="admin-mobile-toggle"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open menu"
          >
            <Menu size={20} />
          </button>
          <div className="admin-topbar-title">
            <span className="serif">Mr. K Nuts and Seeds</span>
            <small>Operations &amp; Commerce Console</small>
          </div>
          <Link to="/" className="btn btn-outline btn-sm">
            Storefront
          </Link>
        </header>

        <main className="admin-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
