import React, { useEffect, useState, useCallback } from 'react';
import {
  Shield,
  LayoutDashboard,
  PackageSearch,
  Users,
  ShoppingBag,
  FileWarning,
  Trash2,
  Edit3,
  CheckCircle2,
  XCircle,
  History,
  Cpu,
  RefreshCw,
  Search,
  X,
} from 'lucide-react';
import { adminService } from '../services/adminService';
import { productService } from '../services/productService';
import { formatPaise } from '../context/CartContext';
import { AlertBanner } from '../components/AlertBanner';

export default function AdminDashboardPage() {
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Data stores
  const [dashboard, setDashboard] = useState(null);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [users, setUsers] = useState([]);
  const [orders, setOrders] = useState([]);
  const [flaggedPrices, setFlaggedPrices] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [errorLogs, setErrorLogs] = useState([]);

  // Filters
  const [productSearch, setProductSearch] = useState('');
  const [productCategoryFilter, setProductCategoryFilter] = useState('');
  const [supplierStatusFilter, setSupplierStatusFilter] = useState('');
  const [userSearch, setUserSearch] = useState('');

  // Product Moderation Modal (Check wrong info / fix category)
  const [modProduct, setModProduct] = useState(null);
  const [modTitle, setModTitle] = useState('');
  const [modDesc, setModDesc] = useState('');
  const [modCatId, setModCatId] = useState('');
  const [modActive, setModActive] = useState(true);
  const [modSaving, setModSaving] = useState(false);

  // Price History Modal
  const [historyModal, setHistoryModal] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [
        dashRes,
        prodRes,
        catRes,
        supRes,
        usrRes,
        ordRes,
        flaggedRes,
        auditRes,
        errRes,
      ] = await Promise.all([
        adminService.getDashboard(5),
        adminService.getProducts({
          search: productSearch || undefined,
          category_id: productCategoryFilter || undefined,
          limit: 50,
        }),
        productService.getCategories(),
        adminService.getSuppliers({ status: supplierStatusFilter || undefined, limit: 50 }),
        adminService.getUsers({ search: userSearch || undefined, limit: 50 }),
        adminService.getOrders({ limit: 50 }),
        adminService.getFlaggedPrices({ limit: 50 }),
        adminService.getAuditLogs({ limit: 50 }),
        adminService.getErrorLogs({ limit: 50 }),
      ]);

      setDashboard(dashRes.data);
      setProducts(prodRes.data || []);
      setCategories(catRes.data || []);
      setSuppliers(supRes.data || []);
      setUsers(usrRes.data || []);
      setOrders(ordRes.data || []);
      setFlaggedPrices(flaggedRes.data || []);
      setAuditLogs(auditRes.data || []);
      setErrorLogs(errRes.data || []);
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to load admin control center.');
    } finally {
      setLoading(false);
    }
  }, [productSearch, productCategoryFilter, supplierStatusFilter, userSearch]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadAll();
    }, 200);
    return () => clearTimeout(timer);
  }, [loadAll]);

  const openModerateModal = (product) => {
    setModProduct(product);
    setModTitle(product.title || '');
    setModDesc(product.description || '');
    setModCatId(String(product.category_id || ''));
    setModActive(Boolean(product.is_active));
  };

  const handleSaveModeration = async (e) => {
    e.preventDefault();
    if (!modProduct) return;
    setModSaving(true);
    setError(null);
    try {
      await adminService.updateProductDetails(modProduct.id, {
        title: modTitle.trim(),
        description: modDesc.trim() || null,
        category_id: parseInt(modCatId, 10),
        is_active: modActive,
      });
      setSuccessMsg(`Updated product "${modTitle}" & recorded admin audit entry.`);
      setModProduct(null);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to update product details.');
    } finally {
      setModSaving(false);
    }
  };

  const handleDeleteProduct = async (product) => {
    if (!window.confirm(`Permanently remove "${product.title}" from catalog?`)) return;
    setError(null);
    try {
      await adminService.deleteProduct(product.id);
      setSuccessMsg(`Product "${product.title}" deleted by admin and logged to audit trail.`);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to delete product.');
    }
  };

  const handleToggleProductStatus = async (product) => {
    setError(null);
    try {
      await adminService.updateProductStatus(product.id, !product.is_active);
      setSuccessMsg(`Product "${product.title}" ${!product.is_active ? 'activated' : 'deactivated'}.`);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to change product status.');
    }
  };

  const handleViewPriceHistory = async (product) => {
    try {
      const res = await adminService.getProductPriceHistory(product.id);
      setHistoryModal({ product, entries: res.data || [] });
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to load price history.');
    }
  };

  const handleSupplierApproval = async (supplierId, status) => {
    setError(null);
    try {
      await adminService.updateSupplierApproval(supplierId, status);
      setSuccessMsg(`Supplier status updated to "${status}".`);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to update supplier status.');
    }
  };

  const handleToggleUserStatus = async (u) => {
    setError(null);
    try {
      await adminService.updateUserStatus(u.id, !u.is_active);
      setSuccessMsg(`User ${u.email} ${!u.is_active ? 'activated' : 'deactivated'}.`);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to update user status.');
    }
  };

  const handleReviewFlaggedLog = async (logId) => {
    setError(null);
    try {
      await adminService.reviewAuditLog(logId, {
        needs_review: false,
        review_note: 'Reviewed and verified by administrator.',
      });
      setSuccessMsg(`Flagged audit log #${logId} marked as reviewed.`);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to review audit log.');
    }
  };

  const pendingSuppliersCount = suppliers.filter((s) => s.status === 'pending').length;

  return (
    <div className="container" style={{ padding: '2rem 1.5rem 4rem 1.5rem' }}>
      {/* Admin Header */}
      <div
        className="card"
        style={{
          padding: '2rem',
          marginBottom: '1.75rem',
          borderColor: 'var(--neon-purple)',
          background: 'radial-gradient(circle at top right, rgba(192, 132, 252, 0.14), transparent 45%), #0b0d12',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '1rem',
        }}
      >
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', marginBottom: '0.4rem' }}>
            <Shield size={20} color="var(--neon-purple)" />
            <span style={{ fontSize: '0.8rem', fontWeight: 800, textTransform: 'uppercase', color: 'var(--neon-purple)', letterSpacing: '0.08em' }}>
              Administrator Control Center
            </span>
          </div>
          <h1 style={{ fontSize: '1.9rem', fontWeight: 800 }}>Platform Oversight & Product Moderation</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem', marginTop: '0.25rem' }}>
            Verify product categories & info, delete violating listings, approve suppliers, and monitor audit/error trails.
          </p>
        </div>

        <button onClick={loadAll} className="btn btn-secondary">
          <RefreshCw size={16} className={loading ? 'spin' : ''} /> Sync Console
        </button>
      </div>

      {error && <AlertBanner type="danger" message={error} onClose={() => setError(null)} />}
      {successMsg && <AlertBanner type="success" message={successMsg} onClose={() => setSuccessMsg(null)} />}

      {/* Neon Navigation Tabs */}
      <div className="tab-bar">
        <button onClick={() => setActiveTab('overview')} className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}>
          <LayoutDashboard size={16} /> Overview
        </button>
        <button onClick={() => setActiveTab('products')} className={`tab-btn ${activeTab === 'products' ? 'active' : ''}`}>
          <PackageSearch size={16} /> All Products & Categories ({products.length})
        </button>
        <button onClick={() => setActiveTab('suppliers')} className={`tab-btn ${activeTab === 'suppliers' ? 'active' : ''}`}>
          <Users size={16} /> Suppliers ({pendingSuppliersCount} pending) & Users
        </button>
        <button onClick={() => setActiveTab('orders')} className={`tab-btn ${activeTab === 'orders' ? 'active' : ''}`}>
          <ShoppingBag size={16} /> Orders ({orders.length})
        </button>
        <button onClick={() => setActiveTab('logs')} className={`tab-btn ${activeTab === 'logs' ? 'active' : ''}`}>
          <FileWarning size={16} /> Flagged Prices ({flaggedPrices.length}) & Logs
        </button>
      </div>

      {/* TAB 1: OVERVIEW */}
      {activeTab === 'overview' && (
        <div>
          <div className="stats-grid">
            <div className="card" style={{ padding: '1.35rem', borderColor: 'var(--border-neon)' }}>
              <div style={{ fontSize: '0.78rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700 }}>
                Total Orders
              </div>
              <div style={{ fontSize: '2.1rem', fontWeight: 800, color: 'var(--primary)', marginTop: '0.3rem' }}>
                {dashboard?.order_count?.total ?? 0}
              </div>
            </div>
            <div className="card" style={{ padding: '1.35rem', borderColor: 'rgba(57, 255, 20, 0.35)' }}>
              <div style={{ fontSize: '0.78rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700 }}>
                Paid Revenue
              </div>
              <div style={{ fontSize: '2.1rem', fontWeight: 800, color: 'var(--success)', marginTop: '0.3rem' }}>
                {formatPaise(dashboard?.total_revenue_paise ?? 0)}
              </div>
            </div>
            <div className="card" style={{ padding: '1.35rem', borderColor: 'rgba(255, 190, 11, 0.35)' }}>
              <div style={{ fontSize: '0.78rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700 }}>
                Pending Suppliers
              </div>
              <div style={{ fontSize: '2.1rem', fontWeight: 800, color: 'var(--warning)', marginTop: '0.3rem' }}>
                {pendingSuppliersCount}
              </div>
            </div>
            <div className="card" style={{ padding: '1.35rem', borderColor: 'rgba(255, 42, 109, 0.35)' }}>
              <div style={{ fontSize: '0.78rem', textTransform: 'uppercase', color: 'var(--text-muted)', fontWeight: 700 }}>
                Flagged Price Alerts
              </div>
              <div style={{ fontSize: '2.1rem', fontWeight: 800, color: 'var(--danger)', marginTop: '0.3rem' }}>
                {flaggedPrices.length}
              </div>
            </div>
          </div>

          {/* Low Stock Table */}
          <div className="card" style={{ padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h2 style={{ fontSize: '1.2rem', fontWeight: 800 }}>Low-Stock Watchlist (&le; 5 units)</h2>
              <button onClick={() => setActiveTab('products')} className="btn btn-primary" style={{ padding: '0.45rem 0.9rem', fontSize: '0.84rem' }}>
                Moderate All Products
              </button>
            </div>
            {(!dashboard?.low_stock_items || dashboard.low_stock_items.length === 0) ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>All active products have healthy stock levels.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Supplier</th>
                      <th>Price</th>
                      <th>Stock Left</th>
                    </tr>
                  </thead>
                  <tbody>
                    {dashboard.low_stock_items.map((item) => (
                      <tr key={item.product_id}>
                        <td style={{ fontWeight: 700 }}>{item.title}</td>
                        <td style={{ color: 'var(--text-muted)' }}>{item.supplier_company}</td>
                        <td style={{ color: 'var(--primary)', fontWeight: 700 }}>{formatPaise(item.unit_price_paise)}</td>
                        <td>
                          <span className="badge badge-danger">{item.stock_quantity} left</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: PRODUCTS MODERATION (CHECK WRONG INFO / CATEGORY + DELETE ANY PRODUCT) */}
      {activeTab === 'products' && (
        <div className="card" style={{ padding: '1.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem', marginBottom: '1.25rem' }}>
            <div>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Marketplace Products Moderation</h2>
              <p style={{ fontSize: '0.86rem', color: 'var(--text-muted)' }}>
                Verify descriptions and categories. Fix misplaced categories or delete non-compliant products.
              </p>
            </div>

            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              <div style={{ position: 'relative' }}>
                <Search size={16} color="var(--primary)" style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)' }} />
                <input
                  type="text"
                  className="form-input"
                  placeholder="Search products..."
                  value={productSearch}
                  onChange={(e) => setProductSearch(e.target.value)}
                  style={{ paddingLeft: '2.25rem', width: '210px' }}
                />
              </div>
              <select
                className="form-input"
                value={productCategoryFilter}
                onChange={(e) => setProductCategoryFilter(e.target.value)}
                style={{ width: '190px' }}
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Photo</th>
                  <th>Product & Info</th>
                  <th>Assigned Category</th>
                  <th>Supplier</th>
                  <th>Price / Stock</th>
                  <th>Status</th>
                  <th>Admin Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id} style={{ opacity: p.is_deleted ? 0.5 : 1 }}>
                    <td>
                      <div className="product-image-frame" style={{ width: '64px', height: '64px', padding: '0.3rem' }}>
                        {p.image_url ? <img src={p.image_url} alt={p.title} /> : <Cpu size={26} color="#0f172a" />}
                      </div>
                    </td>
                    <td style={{ maxWidth: '280px' }}>
                      <div style={{ fontWeight: 700, marginBottom: '0.2rem' }}>{p.title}</div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', lineHeight: 1.35 }}>
                        {p.description ? (p.description.length > 90 ? `${p.description.slice(0, 90)}...` : p.description) : 'No description'}
                      </div>
                    </td>
                    <td>
                      <span className="badge badge-neon">{p.category_name || `Cat #${p.category_id}`}</span>
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.86rem' }}>{p.supplier_company}</td>
                    <td>
                      <div style={{ fontWeight: 800, color: 'var(--primary)' }}>{formatPaise(p.unit_price_paise)}</div>
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Stock: {p.stock_quantity}</div>
                    </td>
                    <td>
                      {p.is_deleted ? (
                        <span className="badge badge-danger">Deleted</span>
                      ) : p.is_active ? (
                        <span className="badge badge-success">Active</span>
                      ) : (
                        <span className="badge badge-warning">Deactivated</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
                        {!p.is_deleted && (
                          <>
                            <button
                              onClick={() => openModerateModal(p)}
                              className="btn btn-secondary"
                              style={{ padding: '0.38rem 0.7rem', fontSize: '0.78rem' }}
                              title="Fix category or wrong information"
                            >
                              <Edit3 size={13} /> Verify / Fix Category
                            </button>
                            <button
                              onClick={() => handleToggleProductStatus(p)}
                              className="btn btn-neon-amber"
                              style={{ padding: '0.38rem 0.7rem', fontSize: '0.78rem' }}
                            >
                              {p.is_active ? 'Deactivate' : 'Activate'}
                            </button>
                            <button
                              onClick={() => handleDeleteProduct(p)}
                              className="btn btn-danger"
                              style={{ padding: '0.38rem 0.7rem', fontSize: '0.78rem' }}
                              title="Soft-delete product"
                            >
                              <Trash2 size={13} /> Delete
                            </button>
                          </>
                        )}
                        <button
                          onClick={() => handleViewPriceHistory(p)}
                          className="btn btn-secondary"
                          style={{ padding: '0.38rem 0.65rem', fontSize: '0.78rem' }}
                          title="Price History"
                        >
                          <History size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: SUPPLIERS & USERS */}
      {activeTab === 'suppliers' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.75rem' }}>
          {/* Suppliers Table */}
          <div className="card" style={{ padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '1rem' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Supplier Approvals & Governance</h2>
              <select
                className="form-input"
                value={supplierStatusFilter}
                onChange={(e) => setSupplierStatusFilter(e.target.value)}
                style={{ width: '180px' }}
              >
                <option value="">All Statuses</option>
                <option value="pending">Pending</option>
                <option value="approved">Approved</option>
                <option value="suspended">Suspended</option>
                <option value="rejected">Rejected</option>
              </select>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Company</th>
                    <th>Tax ID</th>
                    <th>Applicant</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {suppliers.map((s) => (
                    <tr key={s.supplier_profile_id}>
                      <td style={{ fontWeight: 700 }}>{s.company_name}</td>
                      <td style={{ fontFamily: 'monospace', fontSize: '0.84rem' }}>{s.tax_id}</td>
                      <td>
                        <div>{s.applicant_name}</div>
                        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{s.applicant_email}</div>
                      </td>
                      <td>
                        <span
                          className={`badge ${
                            s.status === 'approved'
                              ? 'badge-success'
                              : s.status === 'pending'
                              ? 'badge-warning'
                              : 'badge-danger'
                          }`}
                          style={{ textTransform: 'uppercase' }}
                        >
                          {s.status}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
                          {s.status !== 'approved' && (
                            <button
                              onClick={() => handleSupplierApproval(s.supplier_profile_id, 'approved')}
                              className="btn btn-neon-green"
                              style={{ padding: '0.38rem 0.75rem', fontSize: '0.78rem' }}
                            >
                              <CheckCircle2 size={13} /> Approve
                            </button>
                          )}
                          {s.status !== 'suspended' && (
                            <button
                              onClick={() => handleSupplierApproval(s.supplier_profile_id, 'suspended')}
                              className="btn btn-danger"
                              style={{ padding: '0.38rem 0.75rem', fontSize: '0.78rem' }}
                            >
                              <XCircle size={13} /> Suspend
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Users Table */}
          <div className="card" style={{ padding: '1.5rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '1rem' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Platform Users</h2>
              <input
                type="text"
                className="form-input"
                placeholder="Search users by email or name..."
                value={userSearch}
                onChange={(e) => setUserSearch(e.target.value)}
                style={{ width: '250px' }}
              />
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td style={{ fontWeight: 700 }}>{u.full_name}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{u.email}</td>
                      <td>
                        <span className={`badge ${u.role === 'admin' ? 'badge-purple' : u.role === 'supplier' ? 'badge-success' : 'badge-neon'}`}>
                          {u.role}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${u.is_active ? 'badge-success' : 'badge-danger'}`}>
                          {u.is_active ? 'Active' : 'Deactivated'}
                        </span>
                      </td>
                      <td>
                        {u.role !== 'admin' && (
                          <button
                            onClick={() => handleToggleUserStatus(u)}
                            className={`btn ${u.is_active ? 'btn-danger' : 'btn-neon-green'}`}
                            style={{ padding: '0.38rem 0.75rem', fontSize: '0.78rem' }}
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: ORDERS */}
      {activeTab === 'orders' && (
        <div className="card" style={{ padding: '1.5rem' }}>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, marginBottom: '1rem' }}>All Platform Orders</h2>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Order ID</th>
                  <th>Customer</th>
                  <th>Items</th>
                  <th>Total</th>
                  <th>Status</th>
                  <th>Created At</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((o) => (
                  <tr key={o.order_id}>
                    <td style={{ fontFamily: 'monospace', fontWeight: 700 }}>#{o.order_id}</td>
                    <td>{o.customer_email}</td>
                    <td>{o.item_count}</td>
                    <td style={{ fontWeight: 800, color: 'var(--primary)' }}>{formatPaise(o.total_amount_paise)}</td>
                    <td>
                      <span className={`badge ${o.status === 'paid' ? 'badge-success' : 'badge-warning'}`}>
                        {o.status}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.84rem' }}>
                      {new Date(o.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 5: AUDIT & ERROR LOGS */}
      {activeTab === 'logs' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.75rem' }}>
          {/* Flagged Price Alerts */}
          <div className="card" style={{ padding: '1.5rem', borderColor: 'rgba(255, 190, 11, 0.35)' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--warning)', marginBottom: '1rem' }}>
              Flagged Price Changes (&ge; 50% Shift)
            </h2>
            {flaggedPrices.length === 0 ? (
              <p style={{ color: 'var(--text-muted)' }}>No pending flagged price alerts.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Product ID</th>
                      <th>Old Price</th>
                      <th>New Price</th>
                      <th>Shift</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {flaggedPrices.map((f) => (
                      <tr key={f.audit_log_id}>
                        <td style={{ fontWeight: 700 }}>Product #{f.product_id}</td>
                        <td>{formatPaise(f.metadata?.old_price_paise ?? 0)}</td>
                        <td style={{ color: 'var(--primary)', fontWeight: 700 }}>
                          {formatPaise(f.metadata?.new_price_paise ?? 0)}
                        </td>
                        <td>
                          <span className="badge badge-warning">{f.metadata?.percent_change}%</span>
                        </td>
                        <td>
                          <button
                            onClick={() => handleReviewFlaggedLog(f.audit_log_id)}
                            className="btn btn-neon-green"
                            style={{ padding: '0.38rem 0.75rem', fontSize: '0.78rem' }}
                          >
                            Mark Reviewed
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Audit Logs */}
          <div className="card" style={{ padding: '1.5rem' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, marginBottom: '1rem' }}>Admin & Price Audit Trail</h2>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Action</th>
                    <th>Entity</th>
                    <th>Review</th>
                    <th>Details</th>
                    <th>Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((a) => (
                    <tr key={a.id}>
                      <td>#{a.id}</td>
                      <td>
                        <span className="badge badge-neon">{a.action}</span>
                      </td>
                      <td>
                        {a.entity_type} #{a.entity_id}
                      </td>
                      <td>
                        {a.needs_review ? (
                          <span className="badge badge-warning">Needs Review</span>
                        ) : (
                          <span className="badge badge-success">OK</span>
                        )}
                      </td>
                      <td style={{ fontFamily: 'monospace', fontSize: '0.78rem', color: 'var(--text-muted)', maxWidth: '300px' }}>
                        {JSON.stringify(a.metadata)}
                      </td>
                      <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                        {new Date(a.created_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Error Logs */}
          <div className="card" style={{ padding: '1.5rem' }}>
            <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--danger)', marginBottom: '1rem' }}>
              Runtime & Checkout Error Logs
            </h2>
            {errorLogs.length === 0 ? (
              <p style={{ color: 'var(--text-muted)' }}>No errors logged.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Endpoint</th>
                      <th>Code</th>
                      <th>Status</th>
                      <th>Message</th>
                      <th>Timestamp</th>
                    </tr>
                  </thead>
                  <tbody>
                    {errorLogs.map((err) => (
                      <tr key={err.id}>
                        <td style={{ fontFamily: 'monospace', fontSize: '0.82rem' }}>
                          {err.method} {err.endpoint}
                        </td>
                        <td>
                          <span className="badge badge-danger">{err.error_code}</span>
                        </td>
                        <td>{err.status_code}</td>
                        <td style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{err.error_message}</td>
                        <td style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                          {new Date(err.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Product Moderation Modal (Fix wrong info or category) */}
      {modProduct && (
        <div className="modal-backdrop" onClick={() => setModProduct(null)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.2rem' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--neon-purple)' }}>
                Verify Product Info & Category
              </h2>
              <button onClick={() => setModProduct(null)} className="btn btn-secondary" style={{ padding: '0.35rem' }}>
                <X size={17} />
              </button>
            </div>

            <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', marginBottom: '1.25rem' }}>
              <div className="product-image-frame" style={{ width: '90px', height: '90px', padding: '0.4rem', flexShrink: 0 }}>
                {modProduct.image_url ? (
                  <img src={modProduct.image_url} alt={modProduct.title} />
                ) : (
                  <Cpu size={32} color="#0f172a" />
                )}
              </div>
              <div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                  Supplier: <strong style={{ color: 'var(--text-main)' }}>{modProduct.supplier_company}</strong>
                </div>
                <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--primary)', marginTop: '0.2rem' }}>
                  {formatPaise(modProduct.unit_price_paise)}
                </div>
              </div>
            </div>

            <form onSubmit={handleSaveModeration}>
              <div className="form-group">
                <label className="form-label" htmlFor="mod-cat">
                  Assigned Category (Move if misplaced)
                </label>
                <select
                  id="mod-cat"
                  required
                  className="form-input"
                  value={modCatId}
                  onChange={(e) => setModCatId(e.target.value)}
                >
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="mod-title">
                  Product Title
                </label>
                <input
                  id="mod-title"
                  type="text"
                  required
                  className="form-input"
                  value={modTitle}
                  onChange={(e) => setModTitle(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="mod-desc">
                  Product Description
                </label>
                <textarea
                  id="mod-desc"
                  rows={4}
                  className="form-input"
                  value={modDesc}
                  onChange={(e) => setModDesc(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1.4rem' }}>
                <input
                  id="mod-active"
                  type="checkbox"
                  checked={modActive}
                  onChange={(e) => setModActive(e.target.checked)}
                />
                <label htmlFor="mod-active" style={{ fontSize: '0.9rem', fontWeight: 600 }}>
                  Visible & Active in Catalog
                </label>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  onClick={() => {
                    const target = modProduct;
                    setModProduct(null);
                    handleDeleteProduct(target);
                  }}
                  className="btn btn-danger"
                >
                  <Trash2 size={15} /> Delete Product
                </button>
                <div style={{ display: 'flex', gap: '0.6rem' }}>
                  <button type="button" onClick={() => setModProduct(null)} className="btn btn-secondary">
                    Cancel
                  </button>
                  <button type="submit" disabled={modSaving} className="btn btn-primary">
                    {modSaving ? 'Saving...' : 'Save Moderation Changes'}
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Price History Modal */}
      {historyModal && (
        <div className="modal-backdrop" onClick={() => setHistoryModal(null)}>
          <div className="modal-card" style={{ maxWidth: '520px' }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <h2 style={{ fontSize: '1.2rem', fontWeight: 800, color: 'var(--primary)' }}>
                Price History &bull; {historyModal.product.title}
              </h2>
              <button onClick={() => setHistoryModal(null)} className="btn btn-secondary" style={{ padding: '0.35rem' }}>
                <X size={17} />
              </button>
            </div>
            {historyModal.entries.length === 0 ? (
              <p style={{ color: 'var(--text-muted)' }}>No price mutations recorded yet.</p>
            ) : (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Old Price</th>
                      <th>New Price</th>
                      <th>Changed At</th>
                    </tr>
                  </thead>
                  <tbody>
                    {historyModal.entries.map((h) => (
                      <tr key={h.id}>
                        <td>{formatPaise(h.old_price_paise)}</td>
                        <td style={{ color: 'var(--primary)', fontWeight: 700 }}>{formatPaise(h.new_price_paise)}</td>
                        <td style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                          {new Date(h.changed_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
