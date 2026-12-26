import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { publicApi } from "../services/api";

const StoreContext = createContext(null);

const CART_STORAGE_KEY = "mrk_cart_v1";
const WISHLIST_STORAGE_KEY = "mrk_wishlist_v1";
const COUPON_STORAGE_KEY = "mrk_coupon_v1";

const DEFAULT_SETTINGS = {
  brand_name: "Mr. K Nuts and Seeds",
  tagline: "Pure Goodness. Naturally Better.",
  logo_url: "/images/brand-logo.png",
  announcement_text: "Complimentary shipping on orders above ₹1,499 • Use code PURE10 for 10% off",
  whatsapp_number: "918190987827",
  phone_number: "+91 81909 87827",
  email: "kannanero29@gmail.com",
  address: "Veerappan Chathiram, Erode - 638004, Tamil Nadu",
  delivery_charge: 75,
  free_delivery_threshold: 1499,
  tax_rate: 5,
  tax_label: "GST",
  currency_code: "INR",
  currency_symbol: "₹",
  social_links: {},
};

export function StoreProvider({ children }) {
  const [storefront, setStorefront] = useState({
    settings: DEFAULT_SETTINGS,
    categories: [],
    banners: [],
    testimonials: [],
    offers: [],
  });
  const [loadingStorefront, setLoadingStorefront] = useState(true);

  const [cartItems, setCartItems] = useState(() => {
    try {
      const saved = localStorage.getItem(CART_STORAGE_KEY);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  const [wishlistIds, setWishlistIds] = useState(() => {
    try {
      const saved = localStorage.getItem(WISHLIST_STORAGE_KEY);
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  const [couponCode, setCouponCode] = useState(() => localStorage.getItem(COUPON_STORAGE_KEY) || "");
  const [cartQuote, setCartQuote] = useState(null);
  const [quoteLoading, setQuoteLoading] = useState(false);
  const [cartOpen, setCartOpen] = useState(false);
  const [toasts, setToasts] = useState([]);

  const showToast = useCallback((message, type = "success") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3400);
  }, []);

  const refreshStorefront = useCallback(async () => {
    try {
      const data = await publicApi.getStorefront();
      if (data && data.settings && Array.isArray(data.categories)) {
        setStorefront(data);
      }
    } catch {
      // keep defaults if backend temporarily offline
    } finally {
      setLoadingStorefront(false);
    }
  }, []);

  useEffect(() => {
    refreshStorefront();
  }, [refreshStorefront]);

  useEffect(() => {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cartItems));
  }, [cartItems]);

  useEffect(() => {
    localStorage.setItem(WISHLIST_STORAGE_KEY, JSON.stringify(wishlistIds));
  }, [wishlistIds]);

  useEffect(() => {
    if (couponCode) localStorage.setItem(COUPON_STORAGE_KEY, couponCode);
    else localStorage.removeItem(COUPON_STORAGE_KEY);
  }, [couponCode]);

  // Sync live server-side quote whenever cart or coupon changes
  const refreshCartQuote = useCallback(async () => {
    if (cartItems.length === 0) {
      setCartQuote(null);
      return;
    }
    setQuoteLoading(true);
    try {
      const payloadItems = cartItems.map((it) =>
        it.is_custom_mix
          ? {
              is_custom_mix: true,
              quantity: it.quantity,
              custom_mix_weight_grams: it.custom_mix_weight_grams,
              custom_mix_items: it.custom_mix_items,
              custom_mix_name: it.product_name,
            }
          : {
              variant_id: it.variant_id,
              quantity: it.quantity,
            }
      );
      const quote = await publicApi.quoteCart({
        items: payloadItems,
        coupon_code: couponCode || null,
      });
      setCartQuote(quote);
    } catch (err) {
      if (err.response?.status === 404 || err.response?.status === 400) {
        // Auto-clean stale cart items whose variant IDs no longer exist after DB refresh
        const msg = err.response?.data?.detail || "";
        if (msg.includes("unavailable") || msg.includes("not found")) {
          setCartItems([]);
          showToast("Some older cart items were refreshed. Please re-add from catalogue.", "error");
        }
      }
      setCartQuote(null);
    } finally {
      setQuoteLoading(false);
    }
  }, [cartItems, couponCode, showToast]);

  useEffect(() => {
    refreshCartQuote();
  }, [refreshCartQuote]);

  const addToCart = useCallback(
    (product, variant, quantity = 1) => {
      if (!variant || variant.stock_quantity < 1) {
        showToast("This weight pack is currently out of stock.", "error");
        return;
      }
      setCartItems((prev) => {
        const existingIdx = prev.findIndex((i) => !i.is_custom_mix && i.variant_id === variant.id);
        if (existingIdx > -1) {
          const next = [...prev];
          const newQty = Math.min(next[existingIdx].quantity + quantity, variant.stock_quantity);
          if (newQty === next[existingIdx].quantity) {
            showToast(`Maximum available stock (${variant.stock_quantity}) reached.`, "error");
            return prev;
          }
          next[existingIdx] = { ...next[existingIdx], quantity: newQty, max_stock: variant.stock_quantity };
          return next;
        }
        return [
          ...prev,
          {
            key: `v-${variant.id}`,
            product_id: product.id,
            product_slug: product.slug,
            product_name: product.name,
            image_url: product.primary_image || "/images/prod-cashew.png",
            variant_id: variant.id,
            weight_label: variant.weight_label,
            unit_price: variant.final_price,
            original_price: variant.price,
            discount_percent: variant.discount_percent,
            quantity: Math.min(quantity, variant.stock_quantity),
            max_stock: variant.stock_quantity,
            variants: product.variants || [],
            is_custom_mix: false,
          },
        ];
      });
      showToast(`Added ${product.name} (${variant.weight_label}) to cart`);
      setCartOpen(true);
    },
    [showToast]
  );

  const addCustomMixToCart = useCallback(
    (mixItem) => {
      setCartItems((prev) => [...prev, { ...mixItem, key: `mix-${Date.now()}` }]);
      showToast(`Added ${mixItem.product_name} to cart`);
      setCartOpen(true);
    },
    [showToast]
  );

  const updateCartItemQuantity = useCallback((key, newQty) => {
    if (newQty <= 0) {
      setCartItems((prev) => prev.filter((i) => i.key !== key));
      return;
    }
    setCartItems((prev) =>
      prev.map((i) => {
        if (i.key !== key) return i;
        const capped = i.max_stock ? Math.min(newQty, i.max_stock) : newQty;
        return { ...i, quantity: capped };
      })
    );
  }, []);

  const changeCartItemVariant = useCallback((key, newVariant) => {
    setCartItems((prev) => {
      const current = prev.find((i) => i.key === key);
      if (!current) return prev;
      const otherSame = prev.find((i) => i.key !== key && !i.is_custom_mix && i.variant_id === newVariant.id);
      if (otherSame) {
        return prev
          .filter((i) => i.key !== key)
          .map((i) =>
            i.key === otherSame.key
              ? {
                  ...i,
                  quantity: Math.min(i.quantity + current.quantity, newVariant.stock_quantity),
                  max_stock: newVariant.stock_quantity,
                }
              : i
          );
      }
      return prev.map((i) =>
        i.key === key
          ? {
              ...i,
              key: `v-${newVariant.id}`,
              variant_id: newVariant.id,
              weight_label: newVariant.weight_label,
              unit_price: newVariant.final_price,
              original_price: newVariant.price,
              discount_percent: newVariant.discount_percent,
              max_stock: newVariant.stock_quantity,
              quantity: Math.min(i.quantity, Math.max(1, newVariant.stock_quantity)),
            }
          : i
      );
    });
  }, []);

  const removeFromCart = useCallback((key) => {
    setCartItems((prev) => prev.filter((i) => i.key !== key));
  }, []);

  const clearCart = useCallback(() => {
    setCartItems([]);
    setCouponCode("");
    setCartQuote(null);
  }, []);

  const toggleWishlist = useCallback(
    (productId, productName) => {
      setWishlistIds((prev) => {
        const exists = prev.includes(productId);
        showToast(exists ? `Removed ${productName || "item"} from wishlist` : `Saved ${productName || "item"} to wishlist`);
        return exists ? prev.filter((id) => id !== productId) : [...prev, productId];
      });
    },
    [showToast]
  );

  const cartCount = cartItems.reduce((sum, i) => sum + i.quantity, 0);
  const currency = storefront.settings?.currency_symbol || "₹";

  const formatPrice = useCallback(
    (val) => `${currency}${Number(val || 0).toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`,
    [currency]
  );

  return (
    <StoreContext.Provider
      value={{
        storefront,
        settings: storefront.settings || DEFAULT_SETTINGS,
        categories: storefront.categories || [],
        banners: storefront.banners || [],
        testimonials: storefront.testimonials || [],
        offers: storefront.offers || [],
        loadingStorefront,
        refreshStorefront,
        cartItems,
        cartCount,
        cartQuote,
        quoteLoading,
        couponCode,
        setCouponCode,
        cartOpen,
        setCartOpen,
        addToCart,
        addCustomMixToCart,
        updateCartItemQuantity,
        changeCartItemVariant,
        removeFromCart,
        clearCart,
        wishlistIds,
        toggleWishlist,
        formatPrice,
        showToast,
        toasts,
      }}
    >
      {children}
      <div className="toast-container">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.type === "error" ? "toast-error" : ""}`}>
            <span>{t.message}</span>
          </div>
        ))}
      </div>
    </StoreContext.Provider>
  );
}

export const useStore = () => useContext(StoreContext);
