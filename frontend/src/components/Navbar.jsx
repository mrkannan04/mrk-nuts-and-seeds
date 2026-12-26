import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Heart,
  Menu,
  Search,
  ShoppingBag,
  Sparkles,
  X,
  PhoneCall,
} from "lucide-react";
import { useStore } from "../context/StoreContext";
import "./Navbar.css";

export default function Navbar() {
  const { settings, categories, cartCount, wishlistIds, setCartOpen } = useStore();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    setMobileOpen(false);
    setSearchOpen(false);
  }, [location.pathname, location.search]);

  useEffect(() => {
    document.body.style.overflow = mobileOpen ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [mobileOpen]);

  const handleSearch = (e) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/shop?search=${encodeURIComponent(searchQuery.trim())}`);
      setSearchOpen(false);
      setMobileOpen(false);
    }
  };

  return (
    <header className="site-header">
      {/* Announcement Bar */}
      <div className="announcement-bar">
        <div className="container announcement-inner">
          <span className="announcement-pill">
            <Sparkles size={13} /> {settings.tagline}
          </span>
          <span className="announcement-text">{settings.announcement_text}</span>
          <a
            href={`https://wa.me/${(settings.whatsapp_number || "").replace(/\D/g, "")}`}
            target="_blank"
            rel="noreferrer"
            className="announcement-wa"
          >
            <PhoneCall size={13} /> Order via WhatsApp
          </a>
        </div>
      </div>

      {/* Main Navigation */}
      <div className="nav-shell">
        <div className="container nav-inner">
          <button
            className="mobile-menu-btn"
            aria-label="Open navigation menu"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={22} />
          </button>

          <Link to="/" className="brand-link">
            <img
              src={settings.logo_url || "/images/brand-logo.png"}
              alt={settings.brand_name}
              className="brand-logo"
            />
            <div className="brand-wordmark">
              <span className="brand-title serif">{settings.brand_name}</span>
              <span className="brand-sub">{settings.tagline}</span>
            </div>
          </Link>

          <nav className="desktop-nav" aria-label="Main navigation">
            <NavLink to="/" end className="nav-item">
              Home
            </NavLink>
            <NavLink to="/shop" className="nav-item">
              Shop All
            </NavLink>
            <div className="nav-dropdown">
              <span className="nav-item nav-dropdown-trigger">Collections ▾</span>
              <div className="nav-dropdown-menu">
                {categories.map((c) => (
                  <Link key={c.id} to={`/shop?category=${c.slug}`} className="dropdown-link">
                    <span>{c.name}</span>
                    <small>{c.product_count}</small>
                  </Link>
                ))}
              </div>
            </div>
            <NavLink to="/gift-boxes" className="nav-item">
              Gift Boxes
            </NavLink>
            <NavLink to="/custom-mix" className="nav-item">
              Custom Mix
            </NavLink>
            <NavLink to="/about" className="nav-item">
              Our Story
            </NavLink>
            <NavLink to="/contact" className="nav-item">
              Contact
            </NavLink>
          </nav>

          <div className="nav-actions">
            <button
              className="icon-btn"
              aria-label="Search products"
              onClick={() => setSearchOpen((s) => !s)}
            >
              <Search size={19} />
            </button>
            <Link to="/wishlist" className="icon-btn" aria-label="Wishlist">
              <Heart size={19} />
              {wishlistIds.length > 0 && <span className="icon-badge">{wishlistIds.length}</span>}
            </Link>
            <button
              className="cart-trigger-btn"
              onClick={() => setCartOpen(true)}
              aria-label="Open shopping cart"
            >
              <ShoppingBag size={18} />
              <span className="cart-label">Cart</span>
              <span className="cart-count-pill">{cartCount}</span>
            </button>
          </div>
        </div>

        {/* Expandable Search Bar */}
        {searchOpen && (
          <div className="search-drawer">
            <form onSubmit={handleSearch} className="container search-form">
              <Search size={18} className="search-icon" />
              <input
                type="text"
                className="search-input"
                placeholder="Search Cashew, Badam, Kimia Dates, Honey Gooseberry..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                autoFocus
              />
              <button type="submit" className="btn btn-primary btn-sm">
                Search
              </button>
              <button
                type="button"
                className="icon-btn"
                onClick={() => setSearchOpen(false)}
                aria-label="Close search"
              >
                <X size={18} />
              </button>
            </form>
          </div>
        )}
      </div>

      {/* Mobile Drawer rendered via Portal to body so header backdrop-filter never traps it */}
      {mobileOpen &&
        createPortal(
          <div className="mobile-drawer-backdrop" onClick={() => setMobileOpen(false)}>
            <div className="mobile-drawer" onClick={(e) => e.stopPropagation()}>
              <div className="mobile-drawer-head">
                <span className="serif brand-title">{settings.brand_name}</span>
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Close navigation menu"
                  onClick={() => setMobileOpen(false)}
                >
                  <X size={20} />
                </button>
              </div>
              <form onSubmit={handleSearch} className="mobile-search">
                <input
                  type="text"
                  className="input"
                  placeholder="Search products..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </form>
              <div className="mobile-links">
                <Link to="/" onClick={() => setMobileOpen(false)}>Home</Link>
                <Link to="/shop" onClick={() => setMobileOpen(false)}>Shop All</Link>
                <Link to="/gift-boxes" onClick={() => setMobileOpen(false)}>Gift Boxes</Link>
                <Link to="/custom-mix" onClick={() => setMobileOpen(false)}>Custom Dry-Fruit Mix</Link>
                <Link to="/wishlist" onClick={() => setMobileOpen(false)}>Wishlist ({wishlistIds.length})</Link>
                <Link to="/about" onClick={() => setMobileOpen(false)}>Our Story</Link>
                <Link to="/faq" onClick={() => setMobileOpen(false)}>FAQ</Link>
                <Link to="/contact" onClick={() => setMobileOpen(false)}>Contact Us</Link>
                <hr />
                <div className="mobile-cats-label">Categories</div>
                {categories.map((c) => (
                  <Link
                    key={c.id}
                    to={`/shop?category=${c.slug}`}
                    onClick={() => setMobileOpen(false)}
                  >
                    {c.name}
                  </Link>
                ))}
              </div>
            </div>
          </div>,
          document.body
        )}
    </header>
  );
}
