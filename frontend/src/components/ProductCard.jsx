import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ShoppingCart, Check, AlertCircle, Cpu, Store, Shield } from 'lucide-react';
import { formatPaise, useCart } from '../context/CartContext';
import { useAuth } from '../hooks/useAuth';

export const ProductCard = ({ product }) => {
  const { addItem } = useCart();
  const { isAuthenticated, user } = useAuth();
  const [isAdding, setIsAdding] = useState(false);
  const [addedSuccess, setAddedSuccess] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  const isInStock = product.stock_quantity > 0;

  const handleAddToCart = async (e) => {
    e.preventDefault();
    if (!isInStock || isAdding) return;

    if (!isAuthenticated) {
      window.location.href = '/login';
      return;
    }

    if (user?.role !== 'customer') {
      setErrorMessage('Switch to a customer account to purchase items.');
      return;
    }

    try {
      setIsAdding(true);
      await addItem(product.id, 1);
      setAddedSuccess(true);
      setTimeout(() => setAddedSuccess(false), 2000);
    } catch (err) {
      setErrorMessage(err.response?.data?.error?.message || 'Failed to add item');
      setTimeout(() => setErrorMessage(null), 3000);
    } finally {
      setIsAdding(false);
    }
  };

  return (
    <div className="card" style={{ display: 'flex', flexDirection: 'column' }}>
      <Link to={`/products/${product.id}`} style={{ padding: '1.35rem', flex: 1, display: 'flex', flexDirection: 'column' }}>
        {/* White Background Frame for Product Photo Visibility */}
        <div
          className="product-image-frame"
          style={{
            height: '180px',
            marginBottom: '1rem',
          }}
        >
          {product.image_url ? (
            <img src={product.image_url} alt={product.title} />
          ) : (
            <Cpu size={56} color="#0f172a" />
          )}
        </div>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '0.5rem', marginBottom: '0.45rem' }}>
          <h3
            style={{
              fontSize: '1.04rem',
              fontWeight: 700,
              color: 'var(--text-main)',
              lineHeight: 1.35,
            }}
          >
            {product.title}
          </h3>
          <span className={`badge ${isInStock ? 'badge-success' : 'badge-danger'}`} style={{ whiteSpace: 'nowrap' }}>
            {isInStock ? `${product.stock_quantity} in stock` : 'Out of stock'}
          </span>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginBottom: '0.65rem' }}>
          {product.category_name && (
            <span className="badge badge-neon" style={{ fontSize: '0.7rem' }}>
              {product.category_name}
            </span>
          )}
          {product.supplier_company_name && (
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', alignSelf: 'center' }}>
              by {product.supplier_company_name}
            </span>
          )}
        </div>

        <div style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--primary)', marginTop: 'auto', textShadow: '0 0 10px rgba(0, 245, 212, 0.28)' }}>
          {formatPaise(product.unit_price_paise)}
        </div>
      </Link>

      <div style={{ padding: '0 1.35rem 1.35rem 1.35rem' }}>
        {errorMessage && (
          <div style={{ fontSize: '0.8rem', color: 'var(--danger)', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
            <AlertCircle size={14} />
            <span>{errorMessage}</span>
          </div>
        )}

        {user?.role === 'supplier' ? (
          <Link to="/supplier" className="btn btn-secondary" style={{ width: '100%' }}>
            <Store size={17} /> Manage in Supplier Studio
          </Link>
        ) : user?.role === 'admin' ? (
          <Link to="/admin" className="btn btn-secondary" style={{ width: '100%' }}>
            <Shield size={17} /> Moderate in Admin Console
          </Link>
        ) : (
          <button
            onClick={handleAddToCart}
            disabled={!isInStock || isAdding}
            className={`btn ${addedSuccess ? 'btn-neon-green' : 'btn-primary'}`}
            style={{ width: '100%' }}
          >
            {addedSuccess ? (
              <>
                <Check size={18} /> Added to Cart
              </>
            ) : (
              <>
                <ShoppingCart size={18} /> {isInStock ? 'Add to Cart' : 'Out of Stock'}
              </>
            )}
          </button>
        )}
      </div>
    </div>
  );
};
