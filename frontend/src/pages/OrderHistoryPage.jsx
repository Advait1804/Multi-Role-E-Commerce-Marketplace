import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getMyOrders } from '../services/orderService';
import { formatPaise } from '../context/CartContext';
import AlertBanner from '../components/AlertBanner';
import { Package, Clock, CheckCircle2, ShoppingBag, RefreshCw } from 'lucide-react';

export default function OrderHistoryPage() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const formatDate = (isoString) => {
    if (!isoString) return '';
    return new Date(isoString).toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  useEffect(() => {
    const fetchOrders = async () => {
      try {
        setLoading(true);
        setError('');
        const data = await getMyOrders();
        const list = data.data?.orders || data.orders || (Array.isArray(data.data) ? data.data : []);
        setOrders(list);
      } catch (err) {
        setError(err.response?.data?.error?.message || 'Failed to load order history.');
      } finally {
        setLoading(false);
      }
    };
    fetchOrders();
  }, []);

  if (loading) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
        <RefreshCw size={28} className="spin" color="var(--primary)" style={{ marginBottom: '0.5rem' }} />
        <div>Loading your orders...</div>
      </div>
    );
  }

  return (
    <div className="container" style={{ maxWidth: '1040px', padding: '2rem 1.5rem 4rem 1.5rem' }}>
      <div style={{ marginBottom: '1.75rem' }}>
        <h1 style={{ fontSize: '1.9rem', fontWeight: 800 }}>Your Orders</h1>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem', marginTop: '0.25rem' }}>
          Review past orders, snapshotted purchase prices, and order statuses.
        </p>
      </div>

      {error && <AlertBanner type="danger" message={error} onClose={() => setError('')} />}

      {orders.length === 0 ? (
        <div className="card" style={{ maxWidth: '520px', margin: '0 auto', padding: '3.5rem 2rem', textAlign: 'center' }}>
          <div
            style={{
              display: 'inline-flex',
              padding: '1.15rem',
              borderRadius: 'var(--radius-full)',
              backgroundColor: 'var(--primary-light)',
              color: 'var(--primary)',
              marginBottom: '1rem',
            }}
          >
            <Package size={34} />
          </div>
          <h2 style={{ fontSize: '1.35rem', fontWeight: 700, marginBottom: '0.5rem' }}>No orders placed yet</h2>
          <p style={{ color: 'var(--text-muted)', marginBottom: '1.5rem', fontSize: '0.92rem' }}>
            Once you complete a purchase, immutable order details and price receipts appear here.
          </p>
          <Link to="/" className="btn btn-primary">
            <ShoppingBag size={17} /> Start Shopping
          </Link>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {orders.map((order) => {
            const orderId = order.order_id || order.id;
            const totalPaise = order.total_amount_paise ?? order.total_paise ?? 0;
            const orderNumber = order.order_number || `ORD-${orderId}`;
            return (
              <div key={orderId} className="card">
                <div
                  style={{
                    backgroundColor: '#090b10',
                    padding: '1rem 1.5rem',
                    borderBottom: '1px solid var(--border-color)',
                    display: 'flex',
                    flexWrap: 'wrap',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    gap: '1rem',
                  }}
                >
                  <div>
                    <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: 'var(--text-dim)', fontWeight: 700 }}>
                      Order Placed
                    </div>
                    <div style={{ fontSize: '0.9rem', fontWeight: 600 }}>{formatDate(order.created_at)}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: 'var(--text-dim)', fontWeight: 700 }}>
                      Total
                    </div>
                    <div style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--primary)' }}>
                      {formatPaise(totalPaise)}
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.72rem', textTransform: 'uppercase', color: 'var(--text-dim)', fontWeight: 700 }}>
                      Order #
                    </div>
                    <div style={{ fontFamily: 'monospace', fontSize: '0.85rem', color: 'var(--text-main)' }}>
                      {orderNumber}
                    </div>
                  </div>
                  <span
                    className={`badge ${
                      order.status === 'paid'
                        ? 'badge-success'
                        : order.status === 'pending'
                        ? 'badge-warning'
                        : 'badge-neon'
                    }`}
                    style={{ textTransform: 'uppercase' }}
                  >
                    {order.status === 'paid' ? <CheckCircle2 size={13} /> : <Clock size={13} />}
                    {order.status}
                  </span>
                </div>

                <div style={{ padding: '1.25rem 1.5rem' }}>
                  {order.items && order.items.length > 0 ? (
                    order.items.map((item, idx) => (
                      <div
                        key={item.id || `${orderId}-${item.product_id}-${idx}`}
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          alignItems: 'center',
                          padding: '0.6rem 0',
                          borderBottom: idx < order.items.length - 1 ? '1px solid var(--border-color)' : 'none',
                        }}
                      >
                        <div>
                          <Link
                            to={`/products/${item.product_id}`}
                            style={{ fontWeight: 600, color: 'var(--text-main)' }}
                          >
                            {item.title}
                          </Link>
                          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                            Unit Price: {formatPaise(item.unit_price_paise)} &times; {item.quantity}
                          </div>
                        </div>
                        <div style={{ fontWeight: 700, color: 'var(--primary)' }}>
                          {formatPaise(item.line_total_paise)}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
                      {order.item_count || 0} item(s) in order.
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
