import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShoppingCart, Trash2, ArrowRight, ArrowLeft, RefreshCw, AlertTriangle, Cpu } from 'lucide-react';
import { formatPaise, useCart } from '../context/CartContext';
import { AlertBanner } from '../components/AlertBanner';

export const CartPage = () => {
  const {
    items,
    totalAmountPaise,
    totalItemCount,
    isLoading,
    isSyncing,
    errorMessage,
    updateQuantity,
    removeItem,
    clearCart,
  } = useCart();

  const navigate = useNavigate();

  if (isLoading && items.length === 0) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
        <RefreshCw size={28} className="spin" color="var(--primary)" style={{ marginBottom: '0.5rem' }} />
        <div>Loading your cart...</div>
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center' }}>
        <div className="card" style={{ maxWidth: '520px', margin: '0 auto', padding: '3.5rem 2rem' }}>
          <div
            style={{
              display: 'inline-flex',
              padding: '1.25rem',
              borderRadius: 'var(--radius-full)',
              backgroundColor: 'var(--primary-light)',
              border: '1px solid var(--border-neon)',
              color: 'var(--primary)',
              marginBottom: '1.25rem',
            }}
          >
            <ShoppingCart size={40} />
          </div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '0.5rem' }}>Your Cart is Empty</h2>
          <p style={{ color: 'var(--text-muted)', marginBottom: '1.75rem' }}>
            Browse our catalog to add electronic components, development boards, and modules.
          </p>
          <Link to="/" className="btn btn-primary">
            Explore Catalog
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ padding: '2rem 1.5rem 4rem 1.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
        <h1 style={{ fontSize: '1.85rem', fontWeight: 800 }}>Shopping Cart ({totalItemCount} items)</h1>
        <button
          onClick={clearCart}
          className="btn btn-danger"
          style={{ padding: '0.45rem 0.9rem', fontSize: '0.85rem' }}
        >
          <Trash2 size={15} /> Clear Cart
        </button>
      </div>

      {errorMessage && <AlertBanner type="danger" message={errorMessage} />}

      <div className="two-col-grid">
        {/* Left: Cart Item List */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          {items.map((item) => (
            <div
              key={item.product_id}
              className="card"
              style={{
                padding: '1.25rem',
                display: 'flex',
                gap: '1.25rem',
                alignItems: 'center',
                position: 'relative',
              }}
            >
              {/* Product Thumbnail with Solid White Background */}
              <div
                className="product-image-frame"
                style={{
                  width: '80px',
                  height: '80px',
                  flexShrink: 0,
                  padding: '0.4rem',
                }}
              >
                {item.image_url ? (
                  <img src={item.image_url} alt={item.title} />
                ) : (
                  <Cpu size={32} color="#0f172a" />
                )}
              </div>

              {/* Item Info & Price Updated Badge */}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.25rem' }}>
                  <Link
                    to={`/products/${item.product_id}`}
                    style={{ fontWeight: 700, fontSize: '1rem', color: 'var(--text-main)' }}
                  >
                    {item.title}
                  </Link>

                  {item.hasPriceChanged && (
                    <span className="badge badge-warning" title="Price has changed since you last viewed it">
                      <AlertTriangle size={12} />
                      Price updated (Was {formatPaise(item.old_price_paise)}, Now {formatPaise(item.unit_price_paise)})
                    </span>
                  )}
                </div>

                <div style={{ fontSize: '0.88rem', color: 'var(--text-muted)' }}>
                  Unit Price: <strong style={{ color: 'var(--text-main)' }}>{formatPaise(item.unit_price_paise)}</strong>
                </div>

                <div style={{ fontSize: '0.82rem', color: item.available_stock < item.quantity ? 'var(--danger)' : 'var(--text-muted)', marginTop: '0.15rem' }}>
                  Available stock: {item.available_stock}
                </div>
              </div>

              {/* Quantity Stepper */}
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '0.55rem' }}>
                <div className="qty-stepper">
                  <button
                    type="button"
                    onClick={() => updateQuantity(item.product_id, item.quantity - 1)}
                    disabled={item.quantity <= 1}
                  >
                    -
                  </button>
                  <input
                    type="number"
                    min="1"
                    max={item.available_stock}
                    value={item.quantity}
                    onChange={(e) => {
                      const val = parseInt(e.target.value, 10);
                      if (!isNaN(val) && val >= 1) {
                        updateQuantity(item.product_id, val);
                      }
                    }}
                  />
                  <button
                    type="button"
                    onClick={() => updateQuantity(item.product_id, item.quantity + 1)}
                    disabled={item.quantity >= item.available_stock}
                  >
                    +
                  </button>
                </div>

                <div style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--primary)' }}>
                  {formatPaise(item.line_total_paise)}
                </div>

                <button
                  onClick={() => removeItem(item.product_id)}
                  style={{ background: 'none', border: 'none', color: 'var(--danger)', fontSize: '0.82rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.25rem' }}
                >
                  <Trash2 size={13} /> Remove
                </button>
              </div>
            </div>
          ))}

          {isSyncing && (
            <div style={{ fontSize: '0.85rem', color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '0.4rem', justifyContent: 'flex-end' }}>
              <RefreshCw size={14} className="spin" />
              <span>Saving updates to server...</span>
            </div>
          )}
        </div>

        {/* Right: Order Summary Card */}
        <div className="card" style={{ padding: '1.75rem', position: 'sticky', top: '5.5rem', borderColor: 'var(--border-neon)' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 700, marginBottom: '1.25rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.75rem' }}>
            Order Summary
          </h2>

          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.75rem', fontSize: '0.95rem', color: 'var(--text-muted)' }}>
            <span>Subtotal ({totalItemCount} items)</span>
            <span style={{ fontWeight: 600, color: 'var(--text-main)' }}>{formatPaise(totalAmountPaise)}</span>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '1.25rem', fontSize: '0.95rem', color: 'var(--text-muted)' }}>
            <span>Shipping</span>
            <span style={{ fontWeight: 700, color: 'var(--success)' }}>FREE</span>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', borderTop: '1px solid var(--border-color)', paddingTop: '1rem', marginBottom: '1.5rem', fontSize: '1.3rem', fontWeight: 800 }}>
            <span>Total</span>
            <span style={{ color: 'var(--primary)', textShadow: '0 0 10px rgba(0, 245, 212, 0.3)' }}>
              {formatPaise(totalAmountPaise)}
            </span>
          </div>

          <button
            onClick={() => navigate('/checkout')}
            className="btn btn-primary"
            style={{ width: '100%', padding: '0.85rem', fontSize: '1.05rem' }}
          >
            <span>Proceed to Checkout</span>
            <ArrowRight size={18} />
          </button>

          <Link
            to="/"
            style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.4rem', marginTop: '1rem', fontSize: '0.88rem', color: 'var(--text-muted)' }}
          >
            <ArrowLeft size={14} /> Continue Shopping
          </Link>
        </div>
      </div>
    </div>
  );
};
