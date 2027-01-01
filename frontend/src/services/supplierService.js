import api from './api';

export const supplierService = {
  async getProfile() {
    const response = await api.get('/supplier/profile');
    return response.data;
  },

  async getProducts(params = {}) {
    const response = await api.get('/supplier/products', { params });
    return response.data;
  },

  async createProduct(payload) {
    const response = await api.post('/supplier/products', payload);
    return response.data;
  },

  async updateProduct(productId, payload) {
    const response = await api.put(`/supplier/products/${productId}`, payload);
    return response.data;
  },

  async updateProductPrice(productId, newUnitPricePaise) {
    const response = await api.put(`/supplier/products/${productId}/price`, {
      new_unit_price_paise: newUnitPricePaise,
    });
    return response.data;
  },

  async deleteProduct(productId) {
    const response = await api.delete(`/supplier/products/${productId}`);
    return response.data;
  },

  async uploadImage(file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/supplier/uploads', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
};

export default supplierService;
