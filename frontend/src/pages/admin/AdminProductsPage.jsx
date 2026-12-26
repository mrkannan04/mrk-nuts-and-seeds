import React, { useEffect, useState } from "react";
import { Edit2, FolderPlus, Plus, Trash2, Upload, X } from "lucide-react";
import { adminApi } from "../../services/api";
import { useStore } from "../../context/StoreContext";

const EMPTY_PRODUCT = {
  category_id: "",
  name: "",
  short_tagline: "",
  description: "",
  origin: "",
  badge: "",
  ingredients: "",
  storage_instructions: "",
  health_benefits: [""],
  suggested_uses: [""],
  nutritional_highlights: [{ label: "Energy (per 100g)", value: "" }],
  is_featured: false,
  is_best_seller: false,
  is_new_arrival: false,
  is_gift_box: false,
  is_price_on_request: false,
  is_active: true,
  variants: [
    {
      weight_label: "250g",
      weight_grams: 250,
      sku: "",
      price: 300,
      discount_percent: 0,
      cost_price: 180,
      stock_quantity: 25,
      low_stock_threshold: 10,
      is_default: true,
      is_active: true,
    },
  ],
  images: [],
};

export default function AdminProductsPage() {
  const { formatPrice, showToast, refreshStorefront } = useStore();
  const [tab, setTab] = useState("products");
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_PRODUCT);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);

  const [catForm, setCatForm] = useState({ name: "", description: "", image_url: "", display_order: 0, is_active: true });
  const [editingCatId, setEditingCatId] = useState(null);

  const loadAll = async () => {
    setLoading(true);
    try {
      const [p, c] = await Promise.all([adminApi.listProducts({ search }), adminApi.listCategories()]);
      setProducts(p);
      setCategories(c);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [search]);

  const openCreateModal = () => {
    setEditingId(null);
    setForm({
      ...EMPTY_PRODUCT,
      category_id: categories[0]?.id || "",
    });
    setModalOpen(true);
  };

  const openEditModal = (p) => {
    setEditingId(p.id);
    setForm({
      category_id: p.category_id,
      name: p.name,
      short_tagline: p.short_tagline || "",
      description: p.description || "",
      origin: p.origin || "",
      badge: p.badge || "",
      ingredients: p.ingredients || "",
      storage_instructions: p.storage_instructions || "",
      health_benefits: p.health_benefits?.length ? p.health_benefits : [""],
      suggested_uses: p.suggested_uses?.length ? p.suggested_uses : [""],
      nutritional_highlights: p.nutritional_highlights?.length
        ? p.nutritional_highlights
        : [{ label: "", value: "" }],
      is_featured: p.is_featured,
      is_best_seller: p.is_best_seller,
      is_new_arrival: p.is_new_arrival,
      is_gift_box: p.is_gift_box,
      is_price_on_request: !!p.is_price_on_request,
      is_active: p.is_active,
      variants: p.variants.map((v) => ({ ...v })),
      images: p.images.map((i) => ({ ...i })),
    });
    setModalOpen(true);
  };

  const handleImageUpload = async (e) => {
    const files = Array.from(e.target.files || []);
    if (files.length === 0) return;
    setUploading(true);
    try {
      for (const file of files) {
        const res = await adminApi.uploadImage(file, "products");
        setForm((prev) => ({
          ...prev,
          images: [
            ...prev.images,
            {
              image_url: res.image_url,
              public_id: res.public_id,
              alt_text: prev.name || file.name,
              is_primary: prev.images.length === 0,
              sort_order: prev.images.length,
            },
          ],
        }));
      }
      showToast("Image(s) uploaded successfully");
    } catch (err) {
      showToast(err.response?.data?.detail || "Image upload failed", "error");
    } finally {
      setUploading(false);
    }
  };

  const handleSaveProduct = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...form,
        category_id: Number(form.category_id),
        health_benefits: form.health_benefits.map((s) => s.trim()).filter(Boolean),
        suggested_uses: form.suggested_uses.map((s) => s.trim()).filter(Boolean),
        nutritional_highlights: form.nutritional_highlights.filter((n) => n.label.trim() && n.value.trim()),
        variants: form.variants.map((v) => ({
          ...v,
          weight_grams: Number(v.weight_grams),
          price: Number(v.price),
          discount_percent: Number(v.discount_percent || 0),
          cost_price: Number(v.cost_price || 0),
          stock_quantity: Number(v.stock_quantity || 0),
          low_stock_threshold: Number(v.low_stock_threshold || 10),
        })),
      };
      if (editingId) {
        await adminApi.updateProduct(editingId, payload);
        showToast("Product updated");
      } else {
        await adminApi.createProduct(payload);
        showToast("New product created");
      }
      setModalOpen(false);
      await loadAll();
      refreshStorefront();
    } catch (err) {
      showToast(err.response?.data?.detail || "Could not save product", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (p) => {
    await adminApi.updateProduct(p.id, { is_active: !p.is_active });
    showToast(p.is_active ? "Product hidden from storefront" : "Product activated");
    loadAll();
    refreshStorefront();
  };

  const handleDeleteProduct = async (p) => {
    if (!window.confirm(`Delete or deactivate "${p.name}"?`)) return;
    const res = await adminApi.deleteProduct(p.id, true);
    showToast(res.message);
    loadAll();
    refreshStorefront();
  };

  const handleSaveCategory = async (e) => {
    e.preventDefault();
    try {
      if (editingCatId) {
        await adminApi.updateCategory(editingCatId, catForm);
        showToast("Category updated");
      } else {
        await adminApi.createCategory(catForm);
        showToast("Category created");
      }
      setCatForm({ name: "", description: "", image_url: "", display_order: 0, is_active: true });
      setEditingCatId(null);
      loadAll();
      refreshStorefront();
    } catch (err) {
      showToast(err.response?.data?.detail || "Category save failed", "error");
    }
  };

  return (
    <div className="page-transition">
      <div className="admin-page-head">
        <div>
          <h1>Products &amp; Categories</h1>
          <p>Manage dry fruits, weight variants, nutrition facts, images, and visibility.</p>
        </div>
        <div style={{ display: "flex", gap: "0.6rem" }}>
          <button className="btn btn-outline btn-sm" onClick={() => setTab(tab === "products" ? "categories" : "products")}>
            <FolderPlus size={15} /> {tab === "products" ? "Manage Categories" : "Back to Products"}
          </button>
          <button className="btn btn-primary btn-sm" onClick={openCreateModal}>
            <Plus size={15} /> Add Product
          </button>
        </div>
      </div>

      {tab === "categories" ? (
        <div style={{ display: "grid", gridTemplateColumns: "0.85fr 1.15fr", gap: "1.35rem" }}>
          <form onSubmit={handleSaveCategory} className="admin-card" style={{ display: "grid", gap: "0.85rem", alignSelf: "start" }}>
            <h3 className="serif" style={{ margin: 0 }}>{editingCatId ? "Edit Category" : "Create Category"}</h3>
            <div className="form-field">
              <label className="form-label">Category Name *</label>
              <input required className="input" value={catForm.name} onChange={(e) => setCatForm({ ...catForm, name: e.target.value })} />
            </div>
            <div className="form-field">
              <label className="form-label">Description</label>
              <textarea rows={2} className="textarea" value={catForm.description} onChange={(e) => setCatForm({ ...catForm, description: e.target.value })} />
            </div>
            <div className="form-field">
              <label className="form-label">Image URL</label>
              <input className="input" placeholder="/images/cat-nuts.png" value={catForm.image_url} onChange={(e) => setCatForm({ ...catForm, image_url: e.target.value })} />
            </div>
            <div style={{ display: "flex", gap: "0.6rem" }}>
              <button type="submit" className="btn btn-primary btn-sm">{editingCatId ? "Update" : "Create Category"}</button>
              {editingCatId && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => {
                    setEditingCatId(null);
                    setCatForm({ name: "", description: "", image_url: "", display_order: 0, is_active: true });
                  }}
                >
                  Cancel
                </button>
              )}
            </div>
          </form>

          <div className="admin-card admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Slug</th>
                  <th>Products</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((c) => (
                  <tr key={c.id}>
                    <td><strong>{c.name}</strong></td>
                    <td>{c.slug}</td>
                    <td>{c.product_count}</td>
                    <td><span className={`badge ${c.is_active ? "badge-success" : "badge-danger"}`}>{c.is_active ? "Active" : "Hidden"}</span></td>
                    <td>
                      <button
                        className="btn btn-ghost btn-sm"
                        onClick={() => {
                          setEditingCatId(c.id);
                          setCatForm({ name: c.name, description: c.description || "", image_url: c.image_url || "", display_order: c.display_order, is_active: c.is_active });
                        }}
                      >
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="admin-card">
          <div style={{ marginBottom: "1rem", display: "flex", gap: "0.75rem" }}>
            <input
              className="input"
              style={{ maxWidth: "340px" }}
              placeholder="Search products..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>

          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Category</th>
                  <th>Weights &amp; Prices</th>
                  <th>Highlights</th>
                  <th>Visibility</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {loading ? (
                  <tr><td colSpan={6}>Loading products...</td></tr>
                ) : (
                  products.map((p) => (
                    <tr key={p.id}>
                      <td>
                        <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                          <img
                            src={p.primary_image || "/images/prod-cashew.png"}
                            alt={p.name}
                            style={{ width: "44px", height: "44px", borderRadius: "8px", objectFit: "cover" }}
                          />
                          <div>
                            <strong>{p.name}</strong>
                            <div style={{ fontSize: "0.75rem", color: "var(--ink-500)" }}>{p.origin}</div>
                          </div>
                        </div>
                      </td>
                      <td>{p.category_name}</td>
                      <td>
                        {p.variants.map((v) => (
                          <div key={v.id} style={{ fontSize: "0.78rem" }}>
                            {v.weight_label}: <strong>{formatPrice(v.final_price)}</strong> (Qty: {v.stock_quantity})
                          </div>
                        ))}
                      </td>
                      <td>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.25rem" }}>
                          {p.is_featured && <span className="badge badge-gold">Featured</span>}
                          {p.is_best_seller && <span className="badge badge-forest">Best Seller</span>}
                          {p.is_gift_box && <span className="badge badge-success">Gift</span>}
                        </div>
                      </td>
                      <td>
                        <button
                          type="button"
                          onClick={() => handleToggleActive(p)}
                          className={`badge ${p.is_active ? "badge-success" : "badge-danger"}`}
                          style={{ border: "none", cursor: "pointer" }}
                        >
                          {p.is_active ? "Visible" : "Hidden"}
                        </button>
                      </td>
                      <td>
                        <div style={{ display: "flex", gap: "0.4rem" }}>
                          <button className="btn btn-ghost btn-sm" onClick={() => openEditModal(p)} title="Edit">
                            <Edit2 size={14} />
                          </button>
                          <button className="btn btn-ghost btn-sm" onClick={() => handleDeleteProduct(p)} title="Delete/Deactivate">
                            <Trash2 size={14} color="var(--danger-600)" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Product Editor Modal */}
      {modalOpen && (
        <div className="admin-modal-backdrop" onClick={() => setModalOpen(false)}>
          <div className="admin-modal" onClick={(e) => e.stopPropagation()}>
            <div className="admin-modal-head">
              <h3>{editingId ? "Edit Product" : "Create New Product"}</h3>
              <button className="info-close-btn" onClick={() => setModalOpen(false)}><X size={16} /></button>
            </div>
            <form onSubmit={handleSaveProduct} className="admin-modal-body">
              <div style={{ display: "grid", gridTemplateColumns: "1.3fr 0.7fr", gap: "0.9rem" }}>
                <div className="form-field">
                  <label className="form-label">Product Name *</label>
                  <input required className="input" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                </div>
                <div className="form-field">
                  <label className="form-label">Category *</label>
                  <select className="select" value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                    {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.9rem" }}>
                <div className="form-field">
                  <label className="form-label">Origin</label>
                  <input className="input" value={form.origin} onChange={(e) => setForm({ ...form, origin: e.target.value })} />
                </div>
                <div className="form-field">
                  <label className="form-label">Badge Label</label>
                  <input className="input" placeholder="e.g. W240 Grade" value={form.badge} onChange={(e) => setForm({ ...form, badge: e.target.value })} />
                </div>
              </div>

              <div className="form-field">
                <label className="form-label">Short Tagline</label>
                <input className="input" value={form.short_tagline} onChange={(e) => setForm({ ...form, short_tagline: e.target.value })} />
              </div>

              <div className="form-field">
                <label className="form-label">Description</label>
                <textarea rows={3} className="textarea" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
              </div>

              {/* Flags */}
              <div style={{ display: "flex", flexWrap: "wrap", gap: "1rem", fontSize: "0.85rem", fontWeight: 600 }}>
                {[
                  ["is_featured", "Featured"],
                  ["is_best_seller", "Best Seller"],
                  ["is_new_arrival", "New Arrival"],
                  ["is_gift_box", "Gift Box"],
                  ["is_price_on_request", "Price on Request (Hide Price)"],
                  ["is_active", "Visible on Storefront"],
                ].map(([key, label]) => (
                  <label key={key} style={{ display: "inline-flex", alignItems: "center", gap: "0.4rem" }}>
                    <input type="checkbox" checked={!!form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.checked })} />
                    {label}
                  </label>
                ))}
              </div>

              {/* Images */}
              <div className="form-field">
                <label className="form-label">Product Images (Cloudinary / Upload)</label>
                <div style={{ display: "flex", flexWrap: "wrap", gap: "0.65rem", alignItems: "center" }}>
                  {form.images.map((img, idx) => (
                    <div key={idx} style={{ position: "relative", width: "74px", height: "74px", borderRadius: "8px", overflow: "hidden", border: img.is_primary ? "2px solid var(--gold-500)" : "1px solid var(--border-warm)" }}>
                      <img src={img.image_url} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                      <button
                        type="button"
                        onClick={() => setForm({ ...form, images: form.images.filter((_, i) => i !== idx) })}
                        style={{ position: "absolute", top: 2, right: 2, background: "#000a", color: "#fff", border: "none", borderRadius: "50%", width: 18, height: 18, cursor: "pointer", fontSize: 10 }}
                      >
                        ×
                      </button>
                    </div>
                  ))}
                  <label className="btn btn-outline btn-sm" style={{ cursor: "pointer" }}>
                    <Upload size={14} /> {uploading ? "Uploading..." : "Upload Photo"}
                    <input type="file" multiple accept="image/*" hidden onChange={handleImageUpload} />
                  </label>
                </div>
              </div>

              {/* Weight Variants */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.5rem" }}>
                  <label className="form-label">Weight Variants (100g, 250g, 500g, 1kg) &amp; Stock *</label>
                  <div style={{ display: "flex", gap: "0.45rem", alignItems: "center" }}>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={() => {
                        const val = window.prompt("Enter 1kg rate (₹) to auto-convert 100g, 250g, 500g, 1kg prices:", "1400");
                        const rate1kg = Number(val);
                        if (!rate1kg || rate1kg <= 0) return;
                        const slugPrefix = (form.name || "MRK").replace(/[^a-zA-Z0-9]/g, "").slice(0, 4).toUpperCase() || "ITEM";
                        const packs = [
                          ["100g", 100, "100"],
                          ["250g", 250, "250"],
                          ["500g", 500, "500"],
                          ["1kg", 1000, "1KG"],
                        ];
                        setForm((prev) => ({
                          ...prev,
                          variants: packs.map(([label, grams, code]) => {
                            const price = Math.round((rate1kg * grams) / 10) / 100;
                            return {
                              weight_label: label,
                              weight_grams: grams,
                              sku: `${slugPrefix}-${code}-${Date.now().toString().slice(-3)}`,
                              price,
                              discount_percent: 0,
                              cost_price: Math.round(price * 65) / 100,
                              stock_quantity: 40,
                              low_stock_threshold: 10,
                              is_default: label === "250g",
                              is_active: true,
                            };
                          }),
                        }));
                      }}
                    >
                      Auto-Convert from 1kg Rate
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() =>
                        setForm({
                          ...form,
                          variants: [
                            ...form.variants,
                            { weight_label: "500g", weight_grams: 500, sku: "", price: 500, discount_percent: 0, cost_price: 300, stock_quantity: 20, low_stock_threshold: 10, is_default: false, is_active: true },
                          ],
                        })
                      }
                    >
                      + Add Weight
                    </button>
                  </div>
                </div>
                {form.variants.map((v, idx) => (
                  <div key={idx} style={{ display: "grid", gridTemplateColumns: "1fr 0.8fr 0.9fr 0.8fr 0.8fr 0.8fr auto", gap: "0.45rem", marginBottom: "0.45rem", alignItems: "center" }}>
                    <input className="input" placeholder="250g" value={v.weight_label} onChange={(e) => {
                      const next = [...form.variants]; next[idx].weight_label = e.target.value; setForm({ ...form, variants: next });
                    }} />
                    <input type="number" className="input" placeholder="Grams" value={v.weight_grams} onChange={(e) => {
                      const next = [...form.variants]; next[idx].weight_grams = e.target.value; setForm({ ...form, variants: next });
                    }} />
                    <input type="number" className="input" placeholder="Price" value={v.price} onChange={(e) => {
                      const next = [...form.variants]; next[idx].price = e.target.value; setForm({ ...form, variants: next });
                    }} />
                    <input type="number" className="input" placeholder="Disc%" value={v.discount_percent} onChange={(e) => {
                      const next = [...form.variants]; next[idx].discount_percent = e.target.value; setForm({ ...form, variants: next });
                    }} />
                    <input type="number" className="input" placeholder="Cost" value={v.cost_price} onChange={(e) => {
                      const next = [...form.variants]; next[idx].cost_price = e.target.value; setForm({ ...form, variants: next });
                    }} />
                    <input type="number" className="input" placeholder="Stock" value={v.stock_quantity} onChange={(e) => {
                      const next = [...form.variants]; next[idx].stock_quantity = e.target.value; setForm({ ...form, variants: next });
                    }} />
                    {form.variants.length > 1 && (
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => setForm({ ...form, variants: form.variants.filter((_, i) => i !== idx) })}>×</button>
                    )}
                  </div>
                ))}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.9rem" }}>
                <div className="form-field">
                  <label className="form-label">Ingredients</label>
                  <textarea rows={2} className="textarea" value={form.ingredients} onChange={(e) => setForm({ ...form, ingredients: e.target.value })} />
                </div>
                <div className="form-field">
                  <label className="form-label">Storage Instructions</label>
                  <textarea rows={2} className="textarea" value={form.storage_instructions} onChange={(e) => setForm({ ...form, storage_instructions: e.target.value })} />
                </div>
              </div>

              {/* Health Benefits & Nutrition */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.9rem" }}>
                <div>
                  <label className="form-label">Health Benefits (one per line)</label>
                  <textarea
                    rows={3}
                    className="textarea"
                    value={form.health_benefits.join("\n")}
                    onChange={(e) => setForm({ ...form, health_benefits: e.target.value.split("\n") })}
                  />
                </div>
                <div>
                  <label className="form-label">Suggested Uses (comma separated)</label>
                  <textarea
                    rows={3}
                    className="textarea"
                    value={form.suggested_uses.join(", ")}
                    onChange={(e) => setForm({ ...form, suggested_uses: e.target.value.split(",") })}
                  />
                </div>
              </div>

              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.4rem" }}>
                  <label className="form-label">Nutritional Highlights</label>
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm"
                    onClick={() => setForm({ ...form, nutritional_highlights: [...form.nutritional_highlights, { label: "", value: "" }] })}
                  >
                    + Row
                  </button>
                </div>
                {form.nutritional_highlights.map((n, idx) => (
                  <div key={idx} style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: "0.5rem", marginBottom: "0.4rem" }}>
                    <input className="input" placeholder="Nutrient (e.g. Protein)" value={n.label} onChange={(e) => {
                      const next = [...form.nutritional_highlights]; next[idx].label = e.target.value; setForm({ ...form, nutritional_highlights: next });
                    }} />
                    <input className="input" placeholder="Value (e.g. 18.2 g)" value={n.value} onChange={(e) => {
                      const next = [...form.nutritional_highlights]; next[idx].value = e.target.value; setForm({ ...form, nutritional_highlights: next });
                    }} />
                    <button type="button" className="btn btn-ghost btn-sm" onClick={() => setForm({ ...form, nutritional_highlights: form.nutritional_highlights.filter((_, i) => i !== idx) })}>×</button>
                  </div>
                ))}
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.75rem", paddingTop: "0.5rem" }}>
                <button type="button" className="btn btn-ghost" onClick={() => setModalOpen(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Saving..." : editingId ? "Save Changes" : "Create Product"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
