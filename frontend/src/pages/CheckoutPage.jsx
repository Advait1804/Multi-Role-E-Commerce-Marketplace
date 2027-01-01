import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useCart } from '../hooks/useCart';
import { checkoutOrder } from '../services/orderService';
import { formatPaise } from '../context/CartContext';
import AlertBanner from '../components/AlertBanner';
import { CreditCard, CheckCircle2, AlertTriangle, ArrowLeft, ShieldCheck, ShoppingBag, RefreshCw } from 'lucide-react';

export default function CheckoutPage() {
  const { cart, refreshCart, isLoading: cartLoading } = useCart();

  const [formData, setFormData] = useState({
    full_name: 'Jane Doe',
    address_line1: '42 Tech Park Road',
    address_line2: 'Suite 300',
    city: 'Bengaluru',
    state: 'Karnataka',
    postal_code: '560001',
    phone: '9876543210',
    payment_method: 'mock',
  });

  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [priceChangedAlert, setPriceChangedAlert] = useState(null);
  const [orderSuccess, setOrderSuccess] = useState(null);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!cart || !cart.items || cart.items.length === 0) {
      setErrorMessage('Your cart is empty.');
      return;
    }

    setSubmitting(true);
    setErrorMessage('');
    setPriceChangedAlert(null);

    const payload = {
      shipping_address: {
        full_name: formData.full_name,
        address_line1: formData.address_line1,
        address_line2: formData.address_line2,
        city: formData.city,
        state: formData.state,
        postal_code: formData.postal_code,
        phone: formData.phone,
      },
      payment_method: formData.payment_method,
      expected_total_paise: cart.total_paise,
    };

    try {
      const response = await checkoutOrder(payload);
      const orderData = response?.data || response?.order;
      if (orderData) {
        const normalizedOrder = {
          id: orderData.order_id || orderData.id,
          order_number: orderData.order_number || `ORD-2026-${orderData.order_id || orderData.id || 1}`,
          status: orderData.status || 'paid',
          total_paise: orderData.total_amount_paise || orderData.total_paise || cart.total_paise,
          transaction_id: orderData.transaction_reference || orderData.transaction_id || 'TXN-MOCK-PAID-SUCCESS',
        };
        setOrderSuccess(normalizedOrder);
        await refreshCart();
      }
    } catch (err) {
      const errorData = err.response?.data?.error;
      if (errorData?.code === 'price_changed') {
        const details = errorData.details || {};
        setPriceChangedAlert({
          message: errorData.message || 'One or more item prices have changed.',
          expectedTotal: details.expected_total_paise,
          currentTotal: details.new_total_paise ?? details.current_total_paise,
        });
        await refreshCart();
      } else if (errorData?.message) {
        setErrorMessage(errorData.message);
      } else {
        setErrorMessage('Failed to complete checkout. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (orderSuccess) {
    return (
      <div className="container" style={{ maxWidth: '640px', padding: '3.5rem 1.5rem' }}>
        <div className="card" style={{ padding: '2.5rem', textAlign: 'center', borderColor: 'var(--success)' }}>
          <div
            style={{
              width: '68px',
              height: '68px',
              borderRadius: 'var(--radius-full)',
              backgroundColor: 'var(--success-bg)',
              border: '1px solid var(--success)',
              color: 'var(--success)',
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginBottom: '1rem',
            }}
          >
            <CheckCircle2 size={36} />
          </div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 800, marginBottom: '0.5rem' }}>Order Confirmed!</h1>
          <p style={{ color: 'var(--text-muted)', marginBottom: '1.5rem' }}>
            Thank you for your purchase. Your order number is{' '}
            <strong style={{ color: 'var(--primary)' }}>{orderSuccess.order_number}</strong>.
          </p>

          <div
            style={{
              backgroundColor: 'var(--bg-input)',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--border-color)',
              padding: '1rem 1.25rem',
              marginBottom: '1.75rem',
              textAlign: 'left',
              display: 'flex',
              flexDirection: 'column',
              gap: '0.75rem',
              fontSize: '0.92rem',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.6rem' }}>
              <span style={{ color: 'var(--text-muted)' }}>Status</span>
              <span className="badge badge-success" style={{ textTransform: 'capitalize' }}>
                {orderSuccess.status}
              </span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.6rem' }}>
              <span style={{ color: 'var(--text-muted)' }}>Total Paid</span>
              <span style={{ fontWeight: 800, color: 'var(--primary)' }}>{formatPaise(orderSuccess.total_paise)}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span style={{ color: 'var(--text-muted)' }}>Transaction ID</span>
              <span style={{ fontFamily: 'monospace', fontSize: '0.82rem', color: 'var(--text-main)' }}>
                {orderSuccess.transaction_id}
              </span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.85rem', flexWrap: 'wrap' }}>
            <Link to="/orders" className="btn btn-primary" style={{ flex: 1 }}>
              View Order History
            </Link>
            <Link to="/" className="btn btn-secondary" style={{ flex: 1 }}>
              Continue Shopping
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (cartLoading) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
        <RefreshCw size={28} className="spin" color="var(--primary)" style={{ marginBottom: '0.5rem' }} />
        <div>Loading checkout details...</div>
      </div>
    );
  }

  if (!cart || !cart.items || cart.items.length === 0) {
    return (
      <div className="container" style={{ maxWidth: '520px', padding: '4rem 1.5rem', textAlign: 'center' }}>
        <div className="card" style={{ padding: '3rem 2rem' }}>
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
            <ShoppingBag size={32} />
          </div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '0.5rem' }}>Your cart is empty</h2>
          <p style={{ color: 'var(--text-muted)', marginBottom: '1.5rem' }}>Add some products before proceeding to checkout.</p>
          <Link to="/" className="btn btn-primary">
            <ArrowLeft size={16} /> Explore Catalog
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ padding: '2rem 1.5rem 4rem 1.5rem' }}>
      <div style={{ marginBottom: '1.5rem' }}>
        <Link to="/cart" className="nav-link" style={{ paddingLeft: 0, marginBottom: '0.5rem' }}>
          <ArrowLeft size={16} /> Back to Cart
        </Link>
        <h1 style={{ fontSize: '1.9rem', fontWeight: 800 }}>Checkout</h1>
      </div>

      {priceChangedAlert && (
        <div className="alert alert-warning">
          <AlertTriangle size={20} style={{ flexShrink: 0, marginTop: '0.15rem' }} />
          <div>
            <strong style={{ display: 'block', marginBottom: '0.25rem' }}>Price Changed</strong>
            <div>{priceChangedAlert.message}</div>
            <div style={{ display: 'flex', gap: '1.25rem', marginTop: '0.5rem', fontSize: '0.84rem', fontWeight: 700 }}>
              <span>Expected: {formatPaise(priceChangedAlert.expectedTotal)}</span>
              <span>Updated Total: {formatPaise(priceChangedAlert.currentTotal)}</span>
            </div>
            <div style={{ marginTop: '0.35rem', fontSize: '0.82rem' }}>
              Your cart total has been updated. Please review and click &ldquo;Place Order &amp; Pay&rdquo; again.
            </div>
          </div>
        </div>
      )}

      {errorMessage && <AlertBanner type="danger" message={errorMessage} onClose={() => setErrorMessage('')} />}

      <div className="two-col-grid">
        {/* Shipping & Payment Form */}
        <div>
          <form id="checkout-form" onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div className="card" style={{ padding: '1.75rem' }}>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: '1.25rem', color: 'var(--primary)' }}>
                Shipping Address
              </h2>

              <div className="form-group">
                <label className="form-label">Full Name</label>
                <input
                  type="text"
                  name="full_name"
                  required
                  value={formData.full_name}
                  onChange={handleInputChange}
                  className="form-input"
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Address Line 1</label>
                  <input
                    type="text"
                    name="address_line1"
                    required
                    value={formData.address_line1}
                    onChange={handleInputChange}
                    className="form-input"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Address Line 2 (Optional)</label>
                  <input
                    type="text"
                    name="address_line2"
                    value={formData.address_line2}
                    onChange={handleInputChange}
                    className="form-input"
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">City</label>
                  <input
                    type="text"
                    name="city"
                    required
                    value={formData.city}
                    onChange={handleInputChange}
                    className="form-input"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">State</label>
                  <input
                    type="text"
                    name="state"
                    required
                    value={formData.state}
                    onChange={handleInputChange}
                    className="form-input"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Postal Code</label>
                  <input
                    type="text"
                    name="postal_code"
                    required
                    value={formData.postal_code}
                    onChange={handleInputChange}
                    className="form-input"
                  />
                </div>
              </div>

              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label">Phone Number</label>
                <input
                  type="tel"
                  name="phone"
                  required
                  value={formData.phone}
                  onChange={handleInputChange}
                  className="form-input"
                />
              </div>
            </div>

            <div className="card" style={{ padding: '1.75rem' }}>
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: '1.15rem', color: 'var(--primary)' }}>
                Payment Method
              </h2>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                {[
                  { value: 'mock', label: 'Mock Payment Gateway', sub: 'Simulates instant payment authorization', tag: 'Fast Test' },
                  { value: 'upi', label: 'UPI (Mock)', sub: 'Pay via any UPI App' },
                  { value: 'credit_card', label: 'Credit / Debit Card (Mock)', sub: 'Visa, Mastercard, RuPay' },
                ].map((opt) => {
                  const active = formData.payment_method === opt.value;
                  return (
                    <label
                      key={opt.value}
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '0.85rem',
                        padding: '0.95rem 1.1rem',
                        borderRadius: 'var(--radius-md)',
                        cursor: 'pointer',
                        backgroundColor: active ? 'var(--primary-light)' : 'var(--bg-input)',
                        border: `1px solid ${active ? 'var(--primary)' : 'var(--border-color)'}`,
                      }}
                    >
                      <input
                        type="radio"
                        name="payment_method"
                        value={opt.value}
                        checked={active}
                        onChange={handleInputChange}
                      />
                      <CreditCard size={18} color={active ? 'var(--primary)' : 'var(--text-muted)'} />
                      <div style={{ flex: 1 }}>
                        <div style={{ fontWeight: 700, fontSize: '0.92rem' }}>{opt.label}</div>
                        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{opt.sub}</div>
                      </div>
                      {opt.tag && <span className="badge badge-neon">{opt.tag}</span>}
                    </label>
                  );
                })}
              </div>

              <div
                style={{
                  marginTop: '1rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.5rem',
                  fontSize: '0.82rem',
                  color: 'var(--text-muted)',
                  backgroundColor: 'var(--bg-input)',
                  padding: '0.75rem 1rem',
                  borderRadius: 'var(--radius-md)',
                  border: '1px solid var(--border-color)',
                }}
              >
                <ShieldCheck size={16} color="var(--success)" />
                <span>All transactions are secured with pessimistic locking and price-guard verification.</span>
              </div>
            </div>
          </form>
        </div>

        {/* Order Summary */}
        <div>
          <div className="card" style={{ padding: '1.75rem', position: 'sticky', top: '5.5rem', borderColor: 'var(--border-neon)' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '1.15rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.75rem' }}>
              Order Summary
            </h2>

            <div style={{ maxHeight: '320px', overflowY: 'auto', marginBottom: '1rem' }}>
              {cart.items.map((item) => (
                <div
                  key={item.product_id}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    padding: '0.7rem 0',
                    borderBottom: '1px solid var(--border-color)',
                    fontSize: '0.9rem',
                  }}
                >
                  <div style={{ paddingRight: '0.75rem' }}>
                    <div style={{ fontWeight: 600 }}>{item.title}</div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      Qty: {item.quantity} &times; {formatPaise(item.unit_price_paise)}
                    </div>
                  </div>
                  <div style={{ fontWeight: 700, color: 'var(--primary)' }}>
                    {formatPaise(item.line_total_paise)}
                  </div>
                </div>
              ))}
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem', fontSize: '0.92rem', color: 'var(--text-muted)' }}>
              <span>Items Subtotal</span>
              <span>{formatPaise(cart.total_paise)}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1rem', fontSize: '0.92rem', color: 'var(--text-muted)' }}>
              <span>Shipping</span>
              <span style={{ color: 'var(--success)', fontWeight: 700 }}>FREE</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px solid var(--border-color)', paddingTop: '0.9rem', fontSize: '1.25rem', fontWeight: 800 }}>
              <span>Total Amount</span>
              <span style={{ color: 'var(--primary)' }}>{formatPaise(cart.total_paise)}</span>
            </div>

            <button
              type="submit"
              form="checkout-form"
              disabled={submitting}
              className="btn btn-primary"
              style={{ width: '100%', marginTop: '1.25rem', padding: '0.9rem', fontSize: '1rem' }}
            >
              {submitting ? (
                <>
                  <RefreshCw size={18} className="spin" />
                  <span>Processing Order...</span>
                </>
              ) : (
                <span>Place Order &amp; Pay {formatPaise(cart.total_paise)}</span>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
