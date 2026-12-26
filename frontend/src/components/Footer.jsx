import React from "react";
import { Link } from "react-router-dom";
import { Mail, MapPin, MessageCircle, Phone } from "lucide-react";
import { useStore } from "../context/StoreContext";
import "./Footer.css";

export default function Footer() {
  const { settings, categories } = useStore();
  const waNum = (settings.whatsapp_number || "").replace(/\D/g, "");

  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <div className="footer-logo-row">
            <img
              src={settings.logo_url || "/images/brand-logo.png"}
              alt={settings.brand_name}
              className="footer-logo"
            />
            <div>
              <h3 className="serif">{settings.brand_name}</h3>
              <p className="footer-tagline">{settings.tagline}</p>
            </div>
          </div>
          <p className="footer-desc">
            Hand-graded whole nuts, sun-dried kishmish, orchard dry fruits, and single-origin dates
            sourced directly from trusted growers and packed fresh in airtight botanical jars.
          </p>
          <a
            href={`https://wa.me/${waNum}`}
            target="_blank"
            rel="noreferrer"
            className="btn btn-gold btn-sm"
          >
            <MessageCircle size={16} /> Chat on WhatsApp
          </a>
        </div>

        <div>
          <h4>Collections</h4>
          <ul className="footer-links">
            {categories.map((c) => (
              <li key={c.id}>
                <Link to={`/shop?category=${c.slug}`}>{c.name}</Link>
              </li>
            ))}
            <li>
              <Link to="/custom-mix">Custom Dry-Fruit Mix</Link>
            </li>
          </ul>
        </div>

        <div>
          <h4>Quick Links</h4>
          <ul className="footer-links">
            <li><Link to="/shop?filter=best_seller">Best Sellers</Link></li>
            <li><Link to="/shop?filter=new_arrival">New Arrivals</Link></li>
            <li><Link to="/gift-boxes">Royal Gift Boxes</Link></li>
            <li><Link to="/about">About Our Sourcing</Link></li>
            <li><Link to="/faq">Frequently Asked Questions</Link></li>
            <li><Link to="/privacy-policy">Privacy Policy</Link></li>
            <li><Link to="/terms">Terms &amp; Conditions</Link></li>
          </ul>
        </div>

        <div>
          <h4>Reach Our Pantry</h4>
          <ul className="footer-contact">
            <li>
              <MapPin size={16} />
              <span>{settings.address}</span>
            </li>
            <li>
              <Phone size={16} />
              <span>{settings.phone_number}</span>
            </li>
            <li>
              <Mail size={16} />
              <span>{settings.email}</span>
            </li>
          </ul>
        </div>
      </div>

      <div className="footer-bottom">
        <div className="container footer-bottom-inner">
          <span>© {new Date().getFullYear()} {settings.brand_name}. All rights reserved.</span>
          <Link to="/admin/login" className="footer-admin-link">Admin Portal</Link>
        </div>
      </div>
    </footer>
  );
}
