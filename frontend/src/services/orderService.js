import api from './api';

export const orderService = {
  async checkout(payload) {
    const response = await api.post('/orders/checkout', payload);
    return response.data;
  },

  async getOrders() {
    const response = await api.get('/orders');
    return response.data;
  },

  async getOrderDetail(orderId) {
    const response = await api.get(`/orders/${orderId}`);
    return response.data;
  },
};

export const checkoutOrder = (payload) => orderService.checkout(payload);
export const getMyOrders = () => orderService.getOrders();
export const getOrderDetail = (orderId) => orderService.getOrderDetail(orderId);

export default orderService;
