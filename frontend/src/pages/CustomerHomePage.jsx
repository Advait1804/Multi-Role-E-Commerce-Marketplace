import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Search, RefreshCw, Store, Shield, ArrowRight } from 'lucide-react';
import { productService } from '../services/productService';
import { ProductCard } from '../components/ProductCard';
import { AlertBanner } from '../components/AlertBanner';
import { useAuth } from '../hooks/useAuth';

export const CustomerHomePage = () => {
  const { user } = useAuth();
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);

  const limit = 12;

  useEffect(() => {
    const fetchCats = async () => {
      try {
        const res = await productService.getCategories();
        if (res.success && res.data) {
          setCategories(res.data);
        }
      } catch (err) {
        console.error('Failed to load categories', err);
      }
    };
    fetchCats();
  }, []);

  const loadProducts = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params = { page, limit };
      if (selectedCategory) params.category_id = selectedCategory;
      if (searchTerm.trim()) params.search = searchTerm.trim();

      const res = await productService.getProducts(params);
      if (res.success && res.data) {
        setProducts(res.data);
        setTotal(res.meta?.total || res.data.length);
      }
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to load catalog products.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      loadProducts();
    }, 250);
    return () => clearTimeout(timer);
  }, [selectedCategory, searchTerm, page]);

  return (
    <div className="container" style={{ padding: '2rem 1.5rem 4rem 1.5rem' }}>
      {/* Role workspace quick-switch banner when viewing Storefront as Supplier/Admin */}
      {user?.role === 'supplier' && (
        <div className="alert alert-info" style={{ alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <Store size={18} />
            <span>You are viewing the public storefront as a <strong>Supplier</strong>.</span>
          </div>
          <Link to="/supplier" className="btn btn-primary" style={{ padding: '0.4rem 0.9rem', fontSize: '0.85rem' }}>
            Go to Supplier Studio <ArrowRight size={15} />
          </Link>
        </div>
      )}

      {user?.role === 'admin' && (
        <div className="alert alert-info" style={{ alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
            <Shield size={18} />
            <span>You are viewing the public storefront as an <strong>Administrator</strong>.</span>
          </div>
          <Link to="/admin" className="btn btn-primary" style={{ padding: '0.4rem 0.9rem', fontSize: '0.85rem' }}>
            Open Admin Control Center <ArrowRight size={15} />
          </Link>
        </div>
      )}

      {/* Hero Header */}
      <div
        style={{
          background: 'radial-gradient(circle at top right, rgba(0, 245, 212, 0.14), transparent 45%), linear-gradient(135deg, #000000 0%, #0e1118 100%)',
          color: '#ffffff',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--border-neon)',
          padding: '2.5rem',
          marginBottom: '2rem',
          display: 'flex',
          flexDirection: 'column',
          gap: '1rem',
          boxShadow: '0 10px 30px rgba(0, 0, 0, 0.8), 0 0 24px rgba(0, 245, 212, 0.08)',
        }}
      >
        <span style={{ fontSize: '0.82rem', textTransform: 'uppercase', color: 'var(--primary)', fontWeight: 800, letterSpacing: '0.08em' }}>
          Official Electronics Marketplace
        </span>
        <h1 style={{ fontSize: '2.25rem', fontWeight: 800, letterSpacing: '-0.025em' }}>
          Semiconductors, Dev Boards & Precision Hardware
        </h1>
        <p style={{ color: 'var(--text-muted)', maxWidth: '660px', fontSize: '1.02rem' }}>
          Verified supplier listings, server-authoritative pricing in integer paise, and instant atomic checkout.
        </p>

        {/* Search Bar */}
        <div style={{ position: 'relative', maxWidth: '580px', marginTop: '0.5rem' }}>
          <Search size={20} color="var(--primary)" style={{ position: 'absolute', left: '1rem', top: '50%', transform: 'translateY(-50%)' }} />
          <input
            type="text"
            className="form-input"
            placeholder="Search dev boards, ICs, modules, sensors..."
            value={searchTerm}
            onChange={(e) => {
              setSearchTerm(e.target.value);
              setPage(1);
            }}
            style={{
              paddingLeft: '2.85rem',
              height: '48px',
              fontSize: '1rem',
              borderRadius: 'var(--radius-full)',
              borderColor: 'var(--border-neon)',
            }}
          />
        </div>
      </div>

      {/* Category Filter Pills */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', overflowX: 'auto', paddingBottom: '1rem', marginBottom: '1.5rem' }}>
        <button
          onClick={() => {
            setSelectedCategory(null);
            setPage(1);
          }}
          className={`btn ${selectedCategory === null ? 'btn-primary' : 'btn-secondary'}`}
          style={{ padding: '0.45rem 1.15rem', fontSize: '0.88rem', borderRadius: 'var(--radius-full)' }}
        >
          All Categories
        </button>
        {categories.map((cat) => (
          <button
            key={cat.id}
            onClick={() => {
              setSelectedCategory(cat.id);
              setPage(1);
            }}
            className={`btn ${selectedCategory === cat.id ? 'btn-primary' : 'btn-secondary'}`}
            style={{ padding: '0.45rem 1.15rem', fontSize: '0.88rem', borderRadius: 'var(--radius-full)' }}
          >
            {cat.name}
          </button>
        ))}
      </div>

      {error && <AlertBanner type="danger" message={error} onClose={() => setError(null)} />}

      {/* Product Grid */}
      {isLoading ? (
        <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-muted)' }}>
          <RefreshCw size={28} className="spin" color="var(--primary)" style={{ marginBottom: '0.5rem' }} />
          <div>Loading catalog products...</div>
        </div>
      ) : products.length === 0 ? (
        <div className="card" style={{ padding: '3.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
          <p style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-main)' }}>No products matched your criteria.</p>
          <p style={{ fontSize: '0.9rem', marginTop: '0.25rem' }}>Try clearing filters or search term.</p>
        </div>
      ) : (
        <>
          <div className="grid-products">
            {products.map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>

          {total > limit && (
            <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '1rem', marginTop: '2.5rem' }}>
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="btn btn-secondary"
              >
                Previous
              </button>
              <span style={{ fontSize: '0.9rem', fontWeight: 700, color: 'var(--primary)' }}>
                Page {page} of {Math.ceil(total / limit)}
              </span>
              <button
                disabled={page * limit >= total}
                onClick={() => setPage((p) => p + 1)}
                className="btn btn-secondary"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
};
