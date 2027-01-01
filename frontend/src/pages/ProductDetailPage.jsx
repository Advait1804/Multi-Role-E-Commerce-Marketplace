import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { ArrowLeft, ShoppingCart, Check, ShieldCheck, Truck, RefreshCw, Cpu, Store, Shield } from 'lucide-react';
import { productService } from '../services/productService';
import { formatPaise, useCart } from '../context/CartContext';
import { useAuth } from '../hooks/useAuth';
import { AlertBanner } from '../components/AlertBanner';

export const ProductDetailPage = () => {
  const { id } = useParams();
  const { addItem } = useCart();
  const { isAuthenticated, user } = useAuth();

  const [product, setProduct] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [isLoading, setIsLoading] = useState(true);
  const [isAdding, setIsAdding] = useState(false);
  const [addedSuccess, setAddedSuccess] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchDetail = async () => {
      try {
        setIsLoading(true);
        setError(null);
        const res = await productService.getProduct(id);
        if (res.success && res.data) {
          setProduct(res.data);
        }
      } catch (err) {
        setError(err.response?.data?.error?.message || 'Failed to load product details.');
      } finally {
        setIsLoading(false);
      }
    };
    fetchDetail();
  }, [id]);

  const handleAddToCart = async () => {
    if (!product || product.stock_quantity <= 0 || isAdding) return;

    if (!isAuthenticated) {
      window.location.href = '/login';
      return;
    }

    if (user?.role !== 'customer') {
      setError('Only customers can purchase items.');
      return;
    }

    try {
      setIsAdding(true);
      await addItem(product.id, quantity);
      setAddedSuccess(true);
      setTimeout(() => setAddedSuccess(false), 2000);
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to add item to cart.');
    } finally {
      setIsAdding(false);
    }
  };

  if (isLoading) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
        <RefreshCw size={28} className="spin" color="var(--primary)" style={{ marginBottom: '0.5rem' }} />
        <div>Loading product details...</div>
      </div>
    );
  }

  if (!product) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center' }}>
        <h2 style={{ color: 'var(--text-main)' }}>Product Not Found</h2>
        <Link to="/" className="btn btn-secondary" style={{ marginTop: '1rem' }}>
          Back to Catalog
        </Link>
      </div>
    );
  }

  const isInStock = product.stock_quantity > 0;

  return (
    <div className="container" style={{ padding: '2rem 1.5rem 4rem 1.5rem' }}>
      <Link to="/" className="nav-link" style={{ marginBottom: '1.5rem', paddingLeft: 0 }}>
        <ArrowLeft size={16} /> Back to Catalog
      </Link>

      {error && <AlertBanner type="danger" message={error} onClose={() => setError(null)} />}

      <div className="two-col-grid">
        {/* Left: Product Image with Pure White Background */}
        <div
          className="product-image-frame"
          style={{
            height: '400px',
            borderRadius: 'var(--radius-lg)',
            borderColor: 'var(--border-neon)',
            padding: '1.5rem',
          }}
        >
          {product.image_url ? (
            <img src={product.image_url} alt={product.title} />
          ) : (
            <Cpu size={96} color="#0f172a" />
          )}
        </div>

        {/* Right: Product Details & Purchase Form */}
        <div className="card" style={{ padding: '2rem', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.75rem' }}>
              <span className={`badge ${isInStock ? 'badge-success' : 'badge-danger'}`}>
                {isInStock ? `${product.stock_quantity} units available` : 'Out of stock'}
              </span>
              {product.category_name && <span className="badge badge-neon">{product.category_name}</span>}
            </div>

            <h1 style={{ fontSize: '1.85rem', fontWeight: 800, color: 'var(--text-main)', lineHeight: 1.25 }}>
              {product.title}
            </h1>
            {product.supplier_company_name && (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '0.35rem' }}>
                Supplied by <strong style={{ color: 'var(--primary)' }}>{product.supplier_company_name}</strong>
              </p>
            )}
          </div>

          <div style={{ fontSize: '2.15rem', fontWeight: 800, color: 'var(--primary)', textShadow: '0 0 12px rgba(0, 245, 212, 0.3)' }}>
            {formatPaise(product.unit_price_paise)}
          </div>

          <div style={{ color: 'var(--text-muted)', fontSize: '0.98rem', lineHeight: 1.65 }}>
            {product.description || 'No detailed description provided for this electronic component.'}
          </div>

          {/* Role-appropriate Action */}
          {user?.role === 'supplier' ? (
            <Link to="/supplier" className="btn btn-secondary" style={{ width: '100%' }}>
              <Store size={18} /> Manage Listings in Supplier Studio
            </Link>
          ) : user?.role === 'admin' ? (
            <Link to="/admin" className="btn btn-secondary" style={{ width: '100%' }}>
              <Shield size={18} /> Moderate Product in Admin Console
            </Link>
          ) : isInStock ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
              <div className="qty-stepper">
                <button
                  type="button"
                  onClick={() => setQuantity((q) => Math.max(1, q - 1))}
                  disabled={quantity <= 1}
                >
                  -
                </button>
                <input
                  type="number"
                  min="1"
                  max={product.stock_quantity}
                  value={quantity}
                  onChange={(e) => {
                    const val = parseInt(e.target.value, 10);
                    if (!isNaN(val)) {
                      setQuantity(Math.min(product.stock_quantity, Math.max(1, val)));
                    }
                  }}
                />
                <button
                  type="button"
                  onClick={() => setQuantity((q) => Math.min(product.stock_quantity, q + 1))}
                  disabled={quantity >= product.stock_quantity}
                >
                  +
                </button>
              </div>

              <button
                onClick={handleAddToCart}
                disabled={isAdding}
                className={`btn ${addedSuccess ? 'btn-neon-green' : 'btn-primary'}`}
                style={{ flex: 1, minWidth: '210px', padding: '0.78rem 1.5rem' }}
              >
                {addedSuccess ? (
                  <>
                    <Check size={20} /> Added {quantity} to Cart
                  </>
                ) : (
                  <>
                    <ShoppingCart size={20} /> Add to Cart &bull; {formatPaise(product.unit_price_paise * quantity)}
                  </>
                )}
              </button>
            </div>
          ) : (
            <div className="alert alert-warning">
              This item is currently out of stock. Check back later or contact the supplier.
            </div>
          )}

          {/* Trust Guarantees */}
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: '0.75rem',
              marginTop: '1rem',
              paddingTop: '1.25rem',
              borderTop: '1px solid var(--border-color)',
              fontSize: '0.88rem',
              color: 'var(--text-muted)',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
              <ShieldCheck size={18} color="var(--primary)" />
              <span>Server-authoritative pricing in integer paise. No hidden fees.</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
              <Truck size={18} color="var(--primary)" />
              <span>Fast dispatch from verified electronic suppliers.</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
