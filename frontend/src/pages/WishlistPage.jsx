import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Heart } from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";
import ProductCard from "../components/ProductCard";

export default function WishlistPage() {
  const { wishlistIds } = useStore();
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    publicApi
      .getProducts()
      .then((all) => setProducts(all.filter((p) => wishlistIds.includes(p.id))))
      .finally(() => setLoading(false));
  }, [wishlistIds]);

  return (
    <div className="container page-transition" style={{ padding: "2.5rem 0 4rem" }}>
      <div className="section-head">
        <span className="section-eyebrow">Saved Favorites</span>
        <h1 className="section-title">Your Pantry Wishlist</h1>
      </div>

      {loading ? (
        <p style={{ textAlign: "center" }}>Loading saved items...</p>
      ) : products.length === 0 ? (
        <div className="shop-empty">
          <Heart size={40} strokeWidth={1.3} />
          <h3 className="serif">No saved favorites yet</h3>
          <p>Tap the heart icon on any product card to save it for later.</p>
          <Link to="/shop" className="btn btn-primary btn-sm">Explore Catalogue</Link>
        </div>
      ) : (
        <div className="shop-grid">
          {products.map((p) => (
            <ProductCard key={p.id} product={p} />
          ))}
        </div>
      )}
    </div>
  );
}
