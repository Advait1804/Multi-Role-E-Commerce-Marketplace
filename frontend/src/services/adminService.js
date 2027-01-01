import api from './api';

export const adminService = {
  async getDashboard(lowStockThreshold = 5) {
    const response = await api.get('/admin/dashboard', {
      params: { low_stock_threshold: lowStockThreshold },
    });
    return response.data;
  },

  async getUsers(params = {}) {
    const response = await api.get('/admin/users', { params });
    return response.data;
  },

  async updateUserStatus(userId, isActive) {
    const response = await api.put(`/admin/users/${userId}/status`, { is_active: isActive });
    return response.data;
  },

  async getSuppliers(params = {}) {
    const response = await api.get('/admin/suppliers', { params });
    return response.data;
  },

  async updateSupplierApproval(supplierId, status) {
    const response = await api.put(`/admin/suppliers/${supplierId}/approval`, { status });
    return response.data;
  },

  async getProducts(params = {}) {
    const response = await api.get('/admin/products', { params });
    return response.data;
  },

  async updateProductStatus(productId, isActive) {
    const response = await api.put(`/admin/products/${productId}/status`, { is_active: isActive });
    return response.data;
  },

  async updateProductDetails(productId, payload) {
    const response = await api.put(`/admin/products/${productId}`, payload);
    return response.data;
  },

  async deleteProduct(productId) {
    const response = await api.delete(`/admin/products/${productId}`);
    return response.data;
  },

  async getProductPriceHistory(productId) {
    const response = await api.get(`/admin/products/${productId}/price-history`);
    return response.data;
  },

  async getOrders(params = {}) {
    const response = await api.get('/admin/orders', { params });
    return response.data;
  },

  async getAuditLogs(params = {}) {
    const response = await api.get('/admin/audit-logs', { params });
    return response.data;
  },

  async getFlaggedPrices(params = {}) {
    const response = await api.get('/admin/audit-logs/flagged-prices', { params });
    return response.data;
  },

  async reviewAuditLog(logId, payload) {
    const response = await api.put(`/admin/audit-logs/${logId}/review`, payload);
    return response.data;
  },

  async getErrorLogs(params = {}) {
    const response = await api.get('/admin/error-logs', { params });
    return response.data;
  },
};

export default adminService;
