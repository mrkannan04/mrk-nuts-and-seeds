import React, { useEffect, useState } from "react";
import { Check, Plus, ShoppingBag, Sparkles, Trash2 } from "lucide-react";
import { useStore } from "../context/StoreContext";
import { publicApi } from "../services/api";

export default function CustomMixPage() {
  const { addCustomMixToCart, formatPrice, showToast } = useStore();
  const [products, setProducts] = useState([]);
  const [mixName, setMixName] = useState("My Signature Morning Mix");
  const [packWeight, setPackWeight] = useState(500);
  const [selected, setSelected] = useState([]);
  const [liveQuote, setLiveQuote] = useState(null);

  useEffect(() => {
    publicApi.getProducts({ in_stock: true }).then((list) => {
      const eligible = list.filter((p) => !p.is_gift_box && !p.is_price_on_request && p.variants?.length > 0);
      setProducts(eligible);
      if (eligible.length >= 3) {
        setSelected([
          { product: eligible[0], variant: eligible[0].variants[0], percentage: 40 },
          { product: eligible[1], variant: eligible[1].variants[0], percentage: 35 },
          { product: eligible[2], variant: eligible[2].variants[0], percentage: 25 },
        ]);
      }
    });
  }, []);

  const totalPct = selected.reduce((sum, s) => sum + Number(s.percentage || 0), 0);

  useEffect(() => {
    if (selected.length === 0 || totalPct !== 100) {
      setLiveQuote(null);
      return;
    }
    publicApi
      .quoteCart({
        items: [
          {
            is_custom_mix: true,
            quantity: 1,
            custom_mix_weight_grams: packWeight,
            custom_mix_name: mixName,
            custom_mix_items: selected.map((s) => ({
              variant_id: s.variant.id,
              percentage: Number(s.percentage),
            })),
          },
        ],
      })
      .then((q) => setLiveQuote(q.items?.[0] || null))
      .catch(() => setLiveQuote(null));
  }, [selected, packWeight, mixName, totalPct]);

  const toggleProduct = (prod) => {
    const exists = selected.find((s) => s.product.id === prod.id);
    if (exists) {
      setSelected((prev) => prev.filter((s) => s.product.id !== prod.id));
      return;
    }
    if (selected.length >= 5) {
      showToast("You can combine up to 5 ingredients in one custom jar.", "error");
      return;
    }
    const nextList = [...selected, { product: prod, variant: prod.variants[0], percentage: 20 }];
    // Auto-balance to 100%
    const even = Math.floor(100 / nextList.length);
    const rem = 100 - even * nextList.length;
    setSelected(
      nextList.map((item, idx) => ({
        ...item,
        percentage: idx === 0 ? even + rem : even,
      }))
    );
  };

  const handleAddMix = () => {
    if (totalPct !== 100 || !liveQuote) {
      showToast("Ingredient percentages must total exactly 100%.", "error");
      return;
    }
    addCustomMixToCart({
      product_name: mixName.trim() || "Custom Signature Dry-Fruit Mix",
      weight_label: `${packWeight}g Custom Jar`,
      image_url: "/images/prod-seeds-medley.png",
      unit_price: liveQuote.unit_price,
      quantity: 1,
      max_stock: liveQuote.available_stock,
      is_custom_mix: true,
      custom_mix_weight_grams: packWeight,
      custom_mix_items: selected.map((s) => ({
        variant_id: s.variant.id,
        percentage: Number(s.percentage),
      })),
    });
  };

  return (
    <div className="container page-transition" style={{ padding: "2.5rem 0 4rem" }}>
      <div className="section-head">
        <span className="section-eyebrow"><Sparkles size={13} /> Bespoke Blending</span>
        <h1 className="section-title">Craft Your Custom Dry-Fruit Mix</h1>
        <p className="section-subtitle">
          Choose up to 5 whole-food ingredients, dial in your ideal ratio (100%), and we pack it fresh in an airtight jar.
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.15fr 0.85fr", gap: "2rem", alignItems: "start" }}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))", gap: "1rem" }}>
          {products.map((p) => {
            const isPicked = selected.some((s) => s.product.id === p.id);
            return (
              <button
                key={p.id}
                type="button"
                onClick={() => toggleProduct(p)}
                style={{
                  textAlign: "left",
                  background: isPicked ? "var(--bg-sage-tint)" : "var(--bg-ivory)",
                  border: isPicked ? "2px solid var(--forest-800)" : "1px solid var(--border-warm)",
                  borderRadius: "var(--radius-md)",
                  padding: "0.75rem",
                  cursor: "pointer",
                  display: "flex",
                  flexDirection: "column",
                  gap: "0.45rem",
                }}
              >
                <img
                  src={p.primary_image || "/images/prod-cashew.png"}
                  alt={p.name}
                  style={{ width: "100%", aspectRatio: "4/3", objectFit: "cover", borderRadius: "8px" }}
                />
                <strong style={{ fontSize: "0.9rem", color: "var(--forest-900)" }}>{p.name}</strong>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.78rem", color: "var(--ink-500)" }}>
                  <span>{p.category_name}</span>
                  <span style={{ color: "var(--forest-800)", fontWeight: 700 }}>
                    {isPicked ? <Check size={14} /> : <Plus size={14} />}
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        <aside
          style={{
            background: "var(--bg-ivory)",
            border: "1px solid var(--border-warm)",
            borderRadius: "var(--radius-md)",
            padding: "1.5rem",
            display: "flex",
            flexDirection: "column",
            gap: "1rem",
            position: "sticky",
            top: "100px",
          }}
        >
          <h2 className="serif" style={{ margin: 0, color: "var(--forest-900)" }}>Your Custom Blend</h2>

          <div className="form-field">
            <label className="form-label">Jar Label Name</label>
            <input className="input" value={mixName} onChange={(e) => setMixName(e.target.value)} />
          </div>

          <div className="form-field">
            <label className="form-label">Total Jar Weight</label>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              {[250, 500, 1000].map((w) => (
                <button
                  key={w}
                  type="button"
                  className={`variant-pill ${packWeight === w ? "selected" : ""}`}
                  onClick={() => setPackWeight(w)}
                >
                  {w === 1000 ? "1kg" : `${w}g`}
                </button>
              ))}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {selected.map((s) => (
              <div
                key={s.product.id}
                style={{
                  background: "var(--bg-cream)",
                  padding: "0.7rem",
                  borderRadius: "var(--radius-xs)",
                  border: "1px solid var(--border-subtle)",
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.35rem" }}>
                  <strong style={{ fontSize: "0.86rem" }}>{s.product.name}</strong>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    <span style={{ fontWeight: 700, color: "var(--forest-800)" }}>
                      {s.percentage}% ({Math.round((packWeight * s.percentage) / 100)}g)
                    </span>
                    <button
                      type="button"
                      className="cart-remove"
                      onClick={() => toggleProduct(s.product)}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
                <input
                  type="range"
                  min="5"
                  max="90"
                  step="5"
                  value={s.percentage}
                  style={{ width: "100%", accentColor: "var(--forest-800)" }}
                  onChange={(e) => {
                    const val = Number(e.target.value);
                    setSelected((prev) =>
                      prev.map((item) =>
                        item.product.id === s.product.id ? { ...item, percentage: val } : item
                      )
                    );
                  }}
                />
              </div>
            ))}
          </div>

          <div
            style={{
              padding: "0.65rem 0.9rem",
              borderRadius: "var(--radius-xs)",
              background: totalPct === 100 ? "var(--success-bg)" : "var(--warning-bg)",
              color: totalPct === 100 ? "var(--success-600)" : "var(--warning-600)",
              fontWeight: 700,
              fontSize: "0.85rem",
            }}
          >
            Total Ratio: {totalPct}% {totalPct === 100 ? "— Ready to blend!" : "(Adjust sliders to equal 100%)"}
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "1.1rem", fontWeight: 700 }}>
            <span>Custom Jar Price</span>
            <span>{liveQuote ? formatPrice(liveQuote.unit_price) : "—"}</span>
          </div>

          <button
            type="button"
            className="btn btn-primary"
            disabled={totalPct !== 100 || !liveQuote}
            onClick={handleAddMix}
          >
            <ShoppingBag size={17} /> Add Custom Mix to Cart
          </button>
        </aside>
      </div>
    </div>
  );
}
