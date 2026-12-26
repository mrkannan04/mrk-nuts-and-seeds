import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Filter, Search, SlidersHorizontal, X } from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";
import ProductCard from "../components/ProductCard";
import "./ShopPage.css";

export default function ShopPage({ presetFilter = null, pageTitle = null, pageSubtitle = null }) {
  const { categories } = useStore();
  const [searchParams, setSearchParams] = useSearchParams();

  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "all");
  const [specialFilter, setSpecialFilter] = useState(presetFilter || searchParams.get("filter") || "all");
  const [sort, setSort] = useState("featured");
  const [maxPrice, setMaxPrice] = useState("");
  const [inStockOnly, setInStockOnly] = useState(false);

  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    setCategory(searchParams.get("category") || "all");
    setSpecialFilter(presetFilter || searchParams.get("filter") || "all");
    const qSearch = searchParams.get("search");
    if (qSearch !== null) setSearch(qSearch);
  }, [searchParams, presetFilter]);

  const fetchShopProducts = () => {
    let active = true;
    setLoading(true);
    setLoadError("");
    const params = { sort };
    if (search.trim()) params.search = search.trim();
    if (category && category !== "all") params.category = category;
    if (maxPrice) params.max_price = Number(maxPrice);
    if (inStockOnly) params.in_stock = true;
    if (specialFilter === "best_seller") params.best_seller = true;
    if (specialFilter === "new_arrival") params.new_arrival = true;
    if (specialFilter === "gift_box") params.gift_box = true;

    publicApi
      .getProducts(params)
      .then((res) => {
        if (active) {
          setProducts(Array.isArray(res) ? res : []);
        }
      })
      .catch((err) => {
        if (active) {
          setLoadError(err.response?.data?.detail || err.message || "Could not load products.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchShopProducts();
    }, 160);
    return () => clearTimeout(timer);
  }, [search, category, sort, maxPrice, inStockOnly, specialFilter]);

  const clearFilters = () => {
    setSearch("");
    setCategory("all");
    setSpecialFilter(presetFilter || "all");
    setMaxPrice("");
    setInStockOnly(false);
    setSort("featured");
    setSearchParams({});
  };

  return (
    <div className="container shop-page page-transition">
      <div className="shop-header">
        <div>
          <span className="section-eyebrow">Botanical Pantry Collection</span>
          <h1 className="section-title" style={{ marginBottom: "0.35rem" }}>
            {pageTitle || "Our Complete Harvest"}
          </h1>
          <p className="section-subtitle">
            {pageSubtitle ||
              "Hover or tap any product card to view verified nutrition, ingredients, and storage care."}
          </p>
        </div>
        <div className="shop-count-badge">{products.length} Products</div>
      </div>

      {/* Filter & Search Bar */}
      <div className="shop-controls-bar">
        <div className="shop-search-box">
          <Search size={17} />
          <input
            type="text"
            placeholder="Search nuts, dates, kishmish, benefits..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          {search && (
            <button type="button" onClick={() => setSearch("")} className="clear-search-btn">
              <X size={15} />
            </button>
          )}
        </div>

        <div className="shop-filters-right">
          <div className="filter-inline">
            <SlidersHorizontal size={15} />
            <input
              type="number"
              min="0"
              placeholder="Max Price (₹)"
              className="input price-cap-input"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
            />
          </div>

          <label className="stock-toggle">
            <input
              type="checkbox"
              checked={inStockOnly}
              onChange={(e) => setInStockOnly(e.target.checked)}
            />
            <span>In Stock Only</span>
          </label>

          <select className="select sort-select" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="featured">Sort: Featured</option>
            <option value="best_seller">Best Sellers</option>
            <option value="newest">New Arrivals</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="discount">Highest Discount</option>
          </select>
        </div>
      </div>

      {/* Category & Collection Pills */}
      <div className="category-pills-bar">
        <button
          type="button"
          className={`cat-pill ${category === "all" && specialFilter === "all" ? "active" : ""}`}
          onClick={clearFilters}
        >
          All Harvest
        </button>
        {categories.map((c) => (
          <button
            key={c.id}
            type="button"
            className={`cat-pill ${category === c.slug ? "active" : ""}`}
            onClick={() => {
              setCategory(c.slug);
              setSpecialFilter("all");
            }}
          >
            {c.name}
          </button>
        ))}
        <button
          type="button"
          className={`cat-pill pill-gold ${specialFilter === "best_seller" ? "active" : ""}`}
          onClick={() => {
            setSpecialFilter(specialFilter === "best_seller" ? "all" : "best_seller");
            setCategory("all");
          }}
        >
          Best Sellers
        </button>
        <button
          type="button"
          className={`cat-pill pill-gold ${specialFilter === "new_arrival" ? "active" : ""}`}
          onClick={() => {
            setSpecialFilter(specialFilter === "new_arrival" ? "all" : "new_arrival");
            setCategory("all");
          }}
        >
          New Arrivals
        </button>
      </div>

      {/* Products Grid */}
      {loading ? (
        <div className="shop-grid">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="skeleton-card" />
          ))}
        </div>
      ) : loadError ? (
        <div className="shop-empty">
          <Filter size={34} />
          <h3 className="serif">Could not load products</h3>
          <p>{loadError}</p>
          <button className="btn btn-primary btn-sm" onClick={fetchShopProducts}>
            Retry
          </button>
        </div>
      ) : products.length === 0 ? (
        <div className="shop-empty">
          <Filter size={34} />
          <h3 className="serif">No products match your current filters</h3>
          <p>Try clearing your search or adjusting the maximum price filter.</p>
          <button className="btn btn-primary btn-sm" onClick={clearFilters}>
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="shop-grid">
          {products.map((prod) => (
            <ProductCard key={prod.id} product={prod} />
          ))}
        </div>
      )}
    </div>
  );
}
