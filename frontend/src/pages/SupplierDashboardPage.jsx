import React, { useEffect, useState, useCallback } from 'react';
import {
  Plus,
  Edit3,
  DollarSign,
  Trash2,
  Cpu,
  Store,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Clock,
  X,
} from 'lucide-react';
import { supplierService } from '../services/supplierService';
import { productService } from '../services/productService';
import { formatPaise } from '../context/CartContext';
import { AlertBanner } from '../components/AlertBanner';
import { SupplierProductModal } from '../components/SupplierProductModal';

export default function SupplierDashboardPage() {
  const [profile, setProfile] = useState(null);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Add/Edit Product Modal
  const [modalOpen, setModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);

  // Price Update Modal
  const [priceModalProduct, setPriceModalProduct] = useState(null);
  const [newPriceRupees, setNewPriceRupees] = useState('');
  const [priceSubmitting, setPriceSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [profRes, catsRes] = await Promise.all([
        supplierService.getProfile(),
        productService.getCategories(),
      ]);

      const prof = profRes.data;
      setProfile(prof);
      if (catsRes.success && catsRes.data) {
        setCategories(catsRes.data);
      }

      if (prof?.status === 'approved') {
        const prodRes = await supplierService.getProducts({ page: 1, limit: 50 });
        if (prodRes.success && prodRes.data) {
          setProducts(prodRes.data);
        }
      } else {
        setProducts([]);
      }
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to load supplier studio.');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleOpenAdd = () => {
    setEditingProduct(null);
    setModalOpen(true);
  };

  const handleOpenEdit = (product) => {
    setEditingProduct(product);
    setModalOpen(true);
  };

  const handleOpenPriceModal = (product) => {
    setPriceModalProduct(product);
    setNewPriceRupees(((product.unit_price_paise || 0) / 100).toFixed(2));
  };

  const handlePriceUpdateSubmit = async (e) => {
    e.preventDefault();
    if (!priceModalProduct) return;

    const rupees = Number(newPriceRupees);
    if (isNaN(rupees) || rupees <= 0) {
      setError('New price must be greater than ₹0.');
      return;
    }

    const newPaise = Math.round(rupees * 100);
    setPriceSubmitting(true);
    setError(null);

    try {
      const res = await supplierService.updateProductPrice(priceModalProduct.id, newPaise);
      const flagged = res.data?.audit_flagged;
      setSuccessMsg(
        flagged
          ? `Price updated to ${formatPaise(newPaise)}. Note: Change exceeded alert threshold (${res.data.percent_change}%) and was flagged for admin review.`
          : `Price updated to ${formatPaise(newPaise)} and recorded in price history.`
      );
      setPriceModalProduct(null);
      await loadData();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to update price.');
    } finally {
      setPriceSubmitting(false);
    }
  };

  const handleDeleteProduct = async (product) => {
    if (!window.confirm(`Remove "${product.title}" from the marketplace?`)) return;
    setError(null);
    try {
      await supplierService.deleteProduct(product.id);
      setSuccessMsg(`"${product.title}" has been soft-deleted from catalog.`);
      await loadData();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to delete product.');
    }
  };

  if (isLoading && !profile) {
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center', color: 'var(--text-muted)' }}>
        <RefreshCw size={28} className="spin" color="var(--primary)" style={{ marginBottom: '0.5rem' }} />
        <div>Loading Supplier Studio...</div>
      </div>
    );
  }

  const activeProducts = products.filter((p) => !p.is_deleted);
  const totalStock = activeProducts.reduce((sum, p) => sum + (p.stock_quantity || 0), 0);

  // Calculate live price change percent preview in price modal
  const previewPaise = Math.round((Number(newPriceRupees) || 0) * 100);
  const oldPaise = priceModalProduct?.unit_price_paise || 0;
  const pctChangePreview =
    oldPaise > 0 && previewPaise > 0 ? Math.abs((previewPaise - oldPaise) / oldPaise) * 100 : 0;

  return (
    <div className="container" style={{ padding: '2rem 1.5rem 4rem 1.5rem' }}>
      {/* Header Banner */}
      <div
        className="card"
        style={{
          padding: '2rem',
          marginBottom: '1.75rem',
          borderColor: 'var(--border-neon)',
          background: 'radial-gradient(circle at top right, rgba(57, 255, 20, 0.1), transparent 45%), #0b0d12',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '1.25rem',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '0.45rem' }}>
            <Store size={20} color="var(--primary)" />
            <span style={{ fontSize: '0.8rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--primary)', letterSpacing: '0.07em' }}>
              Supplier Studio &bull; My Inventory Only
            </span>
          </div>
          <h1 style={{ fontSize: '1.9rem', fontWeight: 800 }}>{profile?.company_name || 'Supplier Workspace'}</h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>
              Tax ID / GSTIN: <strong style={{ color: 'var(--text-main)' }}>{profile?.tax_id}</strong>
            </span>
            <span
              className={`badge ${
                profile?.status === 'approved'
                  ? 'badge-success'
                  : profile?.status === 'pending'
                  ? 'badge-warning'
                  : 'badge-danger'
              }`}
              style={{ textTransform: 'uppercase' }}
            >
              {profile?.status === 'approved' ? <CheckCircle2 size={12} /> : <Clock size={12} />}
              {profile?.status}
            </span>
          </div>
        </div>

        {profile?.status === 'approved' && (
          <button onClick={handleOpenAdd} className="btn btn-primary" style={{ padding: '0.78rem 1.35rem', fontSize: '0.96rem' }}>
            <Plus size={19} /> Add New Product
          </button>
        )}
      </div>

      {error && <AlertBanner type="danger" message={error} onClose={() => setError(null)} />}
      {successMsg && <AlertBanner type="success" message={successMsg} onClose={() => setSuccessMsg(null)} />}

      {/* Pending / Non-Approved Notice */}
      {profile?.status !== 'approved' ? (
        <div className="card" style={{ padding: '3rem 2rem', textAlign: 'center', borderColor: 'var(--warning)' }}>
          <AlertTriangle size={40} color="var(--warning)" style={{ marginBottom: '1rem' }} />
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700, marginBottom: '0.5rem' }}>
            Supplier Account {profile?.status === 'pending' ? 'Pending Admin Approval' : `Status: ${profile?.status}`}
          </h2>
          <p style={{ color: 'var(--text-muted)', maxWidth: '560px', margin: '0 auto' }}>
            An administrator must approve your supplier profile before you can publish or edit product listings.
          </p>
        </div>
      ) : (
        <>
          {/* Supplier Stats */}
          <div className="stats-grid">
            <div className="card" style={{ padding: '1.35rem' }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                Your Listed Products
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--primary)', marginTop: '0.25rem' }}>
                {activeProducts.length}
              </div>
            </div>
            <div className="card" style={{ padding: '1.35rem' }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                Total Stock Units
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--success)', marginTop: '0.25rem' }}>
                {totalStock}
              </div>
            </div>
            <div className="card" style={{ padding: '1.35rem' }}>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 700 }}>
                Archived / Deleted
              </div>
              <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-dim)', marginTop: '0.25rem' }}>
                {products.length - activeProducts.length}
              </div>
            </div>
          </div>

          {/* Supplier's Own Products List */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
            <h2 style={{ fontSize: '1.35rem', fontWeight: 800 }}>Your Product Catalog</h2>
            <button onClick={loadData} className="btn btn-secondary" style={{ padding: '0.45rem 0.9rem', fontSize: '0.85rem' }}>
              <RefreshCw size={15} /> Refresh
            </button>
          </div>

          {products.length === 0 ? (
            <div className="card" style={{ padding: '3.5rem 2rem', textAlign: 'center' }}>
              <p style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '0.5rem' }}>You haven&apos;t listed any products yet.</p>
              <p style={{ color: 'var(--text-muted)', marginBottom: '1.5rem' }}>
                Add your first electronic product with name, photo, price, and description.
              </p>
              <button onClick={handleOpenAdd} className="btn btn-primary">
                <Plus size={18} /> Add Your First Product
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {products.map((product) => (
                <div
                  key={product.id}
                  className="card"
                  style={{
                    padding: '1.25rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '1.35rem',
                    flexWrap: 'wrap',
                    opacity: product.is_deleted ? 0.55 : 1,
                  }}
                >
                  {/* White Background Frame for Product Photo */}
                  <div
                    className="product-image-frame"
                    style={{ width: '96px', height: '96px', flexShrink: 0, padding: '0.45rem' }}
                  >
                    {product.image_url ? (
                      <img src={product.image_url} alt={product.title} />
                    ) : (
                      <Cpu size={36} color="#0f172a" />
                    )}
                  </div>

                  {/* Product Metadata */}
                  <div style={{ flex: 1, minWidth: '240px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', flexWrap: 'wrap', marginBottom: '0.35rem' }}>
                      <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>{product.title}</h3>
                      {product.category_name && <span className="badge badge-neon">{product.category_name}</span>}
                      {product.is_deleted ? (
                        <span className="badge badge-danger">Soft-Deleted</span>
                      ) : product.is_active ? (
                        <span className="badge badge-success">Active</span>
                      ) : (
                        <span className="badge badge-warning">Inactive</span>
                      )}
                    </div>

                    <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', marginBottom: '0.5rem', maxWidth: '720px' }}>
                      {product.description || 'No description provided.'}
                    </p>

                    <div style={{ display: 'flex', gap: '1.25rem', fontSize: '0.88rem', flexWrap: 'wrap' }}>
                      <span>
                        Price: <strong style={{ color: 'var(--primary)', fontSize: '1rem' }}>{formatPaise(product.unit_price_paise)}</strong>
                      </span>
                      <span>
                        Stock: <strong style={{ color: 'var(--text-main)' }}>{product.stock_quantity}</strong> units
                      </span>
                    </div>
                  </div>

                  {/* Supplier Actions (Own Products Only) */}
                  {!product.is_deleted && (
                    <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
                      <button
                        onClick={() => handleOpenEdit(product)}
                        className="btn btn-secondary"
                        style={{ padding: '0.5rem 0.9rem', fontSize: '0.85rem' }}
                        title="Edit photo, name, description, stock, or category"
                      >
                        <Edit3 size={15} /> Edit Info / Photo
                      </button>
                      <button
                        onClick={() => handleOpenPriceModal(product)}
                        className="btn btn-neon-amber"
                        style={{ padding: '0.5rem 0.9rem', fontSize: '0.85rem' }}
                        title="Update product price"
                      >
                        <DollarSign size={15} /> Change Price
                      </button>
                      <button
                        onClick={() => handleDeleteProduct(product)}
                        className="btn btn-danger"
                        style={{ padding: '0.5rem 0.9rem', fontSize: '0.85rem' }}
                        title="Soft-delete product"
                      >
                        <Trash2 size={15} /> Delete
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {/* Add / Edit Product Modal */}
      <SupplierProductModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onSaved={() => {
          setSuccessMsg(editingProduct ? 'Product details and photo updated!' : 'New product published to catalog!');
          loadData();
        }}
        categories={categories}
        initialProduct={editingProduct}
      />

      {/* Dedicated Price Update Modal */}
      {priceModalProduct && (
        <div className="modal-backdrop" onClick={() => setPriceModalProduct(null)}>
          <div className="modal-card" style={{ maxWidth: '460px' }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--warning)' }}>
                Change Product Price
              </h2>
              <button onClick={() => setPriceModalProduct(null)} className="btn btn-secondary" style={{ padding: '0.35rem' }}>
                <X size={17} />
              </button>
            </div>

            <p style={{ fontSize: '0.9rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
              Updating price for <strong style={{ color: 'var(--text-main)' }}>{priceModalProduct.title}</strong>. Current price:{' '}
              <strong style={{ color: 'var(--primary)' }}>{formatPaise(priceModalProduct.unit_price_paise)}</strong>.
            </p>

            <form onSubmit={handlePriceUpdateSubmit}>
              <div className="form-group">
                <label className="form-label" htmlFor="new-price-rupees">
                  New Unit Price (₹ INR)
                </label>
                <input
                  id="new-price-rupees"
                  type="number"
                  step="0.01"
                  min="0.01"
                  required
                  className="form-input"
                  value={newPriceRupees}
                  onChange={(e) => setNewPriceRupees(e.target.value)}
                />
              </div>

              {pctChangePreview >= 50 && (
                <div className="alert alert-warning" style={{ fontSize: '0.84rem' }}>
                  <AlertTriangle size={18} style={{ flexShrink: 0 }} />
                  <span>
                    Price shift of <strong>{pctChangePreview.toFixed(1)}%</strong> exceeds 50% and will be flagged for admin audit review.
                  </span>
                </div>
              )}

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem', marginTop: '1.25rem' }}>
                <button type="button" onClick={() => setPriceModalProduct(null)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={priceSubmitting} className="btn btn-neon-amber">
                  {priceSubmitting ? 'Updating...' : 'Update Price'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
