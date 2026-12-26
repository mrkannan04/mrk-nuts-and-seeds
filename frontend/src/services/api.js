import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 20000,
});

// Attach Admin JWT automatically for /admin routes
api.interceptors.request.use((config) => {
  if (config.url && config.url.includes("/admin")) {
    const token = localStorage.getItem("mrk_admin_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (
      error.response?.status === 401 &&
      error.config?.url?.includes("/admin") &&
      !error.config?.url?.includes("/admin/auth/login")
    ) {
      localStorage.removeItem("mrk_admin_token");
      localStorage.removeItem("mrk_admin_user");
    }
    return Promise.reject(error);
  }
);

export const publicApi = {
  getStorefront: () => api.get("/public/storefront").then((r) => r.data),
  getProducts: (params = {}) => api.get("/public/products", { params }).then((r) => r.data),
  getProduct: (slug) => api.get(`/public/products/${slug}`).then((r) => r.data),
  submitReview: (slug, data) => api.post(`/public/products/${slug}/reviews`, data).then((r) => r.data),
  quoteCart: (data) => api.post("/public/cart/quote", data).then((r) => r.data),
  checkoutWhatsApp: (data) => api.post("/public/checkout/whatsapp", data).then((r) => r.data),
  submitContact: (data) => api.post("/public/contact", data).then((r) => r.data),
};

export const adminApi = {
  login: (data) => api.post("/admin/auth/login", data).then((r) => r.data),
  me: () => api.get("/admin/auth/me").then((r) => r.data),
  changePassword: (data) => api.post("/admin/auth/change-password", data).then((r) => r.data),
  listUsers: () => api.get("/admin/auth/users").then((r) => r.data),
  createUser: (data) => api.post("/admin/auth/users", data).then((r) => r.data),
  toggleUser: (id) => api.patch(`/admin/auth/users/${id}/toggle`).then((r) => r.data),

  getOverview: () => api.get("/admin/dashboard/overview").then((r) => r.data),

  uploadImage: (file, subfolder = "products") => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("subfolder", subfolder);
    return api.post("/admin/uploads/image", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
  },

  listCategories: () => api.get("/admin/categories").then((r) => r.data),
  createCategory: (data) => api.post("/admin/categories", data).then((r) => r.data),
  updateCategory: (id, data) => api.put(`/admin/categories/${id}`, data).then((r) => r.data),
  deleteCategory: (id) => api.delete(`/admin/categories/${id}`).then((r) => r.data),

  listProducts: (params = {}) => api.get("/admin/products", { params }).then((r) => r.data),
  createProduct: (data) => api.post("/admin/products", data).then((r) => r.data),
  updateProduct: (id, data) => api.put(`/admin/products/${id}`, data).then((r) => r.data),
  deleteProduct: (id, permanent = false) =>
    api.delete(`/admin/products/${id}`, { params: { permanent } }).then((r) => r.data),

  listInventory: (params = {}) => api.get("/admin/inventory", { params }).then((r) => r.data),
  adjustInventory: (data) => api.post("/admin/inventory/adjust", data).then((r) => r.data),
  listMovements: (params = {}) => api.get("/admin/inventory/movements", { params }).then((r) => r.data),

  listOrders: (params = {}) => api.get("/admin/orders", { params }).then((r) => r.data),
  getOrder: (id) => api.get(`/admin/orders/${id}`).then((r) => r.data),
  updateOrderStatus: (id, data) => api.patch(`/admin/orders/${id}/status`, data).then((r) => r.data),
  updateOrderPayment: (id, data) => api.patch(`/admin/orders/${id}/payment`, data).then((r) => r.data),

  listCustomers: (params = {}) => api.get("/admin/customers", { params }).then((r) => r.data),
  getCustomer: (id) => api.get(`/admin/customers/${id}`).then((r) => r.data),

  listInvoices: () => api.get("/admin/invoices").then((r) => r.data),
  previewInvoice: (orderId) => api.get(`/admin/invoices/order/${orderId}/preview`).then((r) => r.data),
  generateInvoice: (orderId, regenerate = false) =>
    api.post(`/admin/invoices/order/${orderId}/generate`, null, { params: { regenerate } }).then((r) => r.data),
  downloadInvoicePdf: (orderId) =>
    api.get(`/admin/invoices/order/${orderId}/pdf`, { responseType: "blob" }).then((r) => r.data),
  exportInvoices: (format = "xlsx") =>
    api.get("/admin/invoices/export", { params: { format }, responseType: "blob" }).then((r) => r.data),

  listBanners: () => api.get("/admin/marketing/banners").then((r) => r.data),
  createBanner: (data) => api.post("/admin/marketing/banners", data).then((r) => r.data),
  updateBanner: (id, data) => api.put(`/admin/marketing/banners/${id}`, data).then((r) => r.data),
  deleteBanner: (id) => api.delete(`/admin/marketing/banners/${id}`).then((r) => r.data),

  listCoupons: () => api.get("/admin/marketing/coupons").then((r) => r.data),
  createCoupon: (data) => api.post("/admin/marketing/coupons", data).then((r) => r.data),
  updateCoupon: (id, data) => api.put(`/admin/marketing/coupons/${id}`, data).then((r) => r.data),
  deleteCoupon: (id) => api.delete(`/admin/marketing/coupons/${id}`).then((r) => r.data),

  listTestimonials: () => api.get("/admin/marketing/testimonials").then((r) => r.data),
  createTestimonial: (data) => api.post("/admin/marketing/testimonials", data).then((r) => r.data),
  updateTestimonial: (id, data) => api.put(`/admin/marketing/testimonials/${id}`, data).then((r) => r.data),
  deleteTestimonial: (id) => api.delete(`/admin/marketing/testimonials/${id}`).then((r) => r.data),

  listReviews: () => api.get("/admin/marketing/reviews").then((r) => r.data),
  toggleReview: (id) => api.patch(`/admin/marketing/reviews/${id}/toggle`).then((r) => r.data),

  listExpenses: () => api.get("/admin/marketing/expenses").then((r) => r.data),
  createExpense: (data) => api.post("/admin/marketing/expenses", data).then((r) => r.data),
  deleteExpense: (id) => api.delete(`/admin/marketing/expenses/${id}`).then((r) => r.data),

  listContactMessages: () => api.get("/admin/marketing/contact-messages").then((r) => r.data),
  resolveContactMessage: (id) => api.patch(`/admin/marketing/contact-messages/${id}/resolve`).then((r) => r.data),

  getReport: (reportType) => api.get(`/admin/reports/${reportType}`).then((r) => r.data),
  exportReport: (reportType, format = "xlsx") =>
    api.get(`/admin/reports/${reportType}/export`, { params: { format }, responseType: "blob" }).then((r) => r.data),

  getSettings: () => api.get("/admin/settings").then((r) => r.data),
  updateSettings: (data) => api.put("/admin/settings", data).then((r) => r.data),
};

export function triggerBlobDownload(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
