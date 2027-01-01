import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Cpu, ShoppingCart, User, LogOut, Package, Store, Shield } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useCart } from '../hooks/useCart';

export const Navbar = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const { totalItemCount } = useCart();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const isActive = (path) =>
    location.pathname === path || (path !== '/' && location.pathname.startsWith(path));

  const roleBadgeClass =
    user?.role === 'admin'
      ? 'badge-purple'
      : user?.role === 'supplier'
      ? 'badge-success'
      : 'badge-neon';

  const homeTarget =
    user?.role === 'admin' ? '/admin' : user?.role === 'supplier' ? '/supplier' : '/';

  return (
    <header className="navbar">
      <div className="container nav-container">
        <Link to={homeTarget} className="brand-logo">
          <Cpu size={26} color="var(--primary)" />
          <span>VoltMart</span>
          <span className="brand-badge">NeonGrid</span>
        </Link>

        <div className="nav-links">
          {(!isAuthenticated || user?.role === 'customer') && (
            <Link to="/" className={`nav-link ${isActive('/') && location.pathname === '/' ? 'active' : ''}`}>
              Catalog
            </Link>
          )}

          {isAuthenticated && user?.role === 'customer' && (
            <>
              <Link to="/orders" className={`nav-link ${isActive('/orders') ? 'active' : ''}`}>
                <Package size={16} />
                <span>Orders</span>
              </Link>
              <Link to="/cart" className="cart-icon-btn" title="View Cart">
                <ShoppingCart size={20} />
                {totalItemCount > 0 && <span className="cart-badge-count">{totalItemCount}</span>}
              </Link>
            </>
          )}

          {isAuthenticated && user?.role === 'supplier' && (
            <>
              <Link to="/supplier" className={`nav-link ${isActive('/supplier') ? 'active' : ''}`}>
                <Store size={16} />
                <span>Supplier Studio</span>
              </Link>
              <Link to="/" className={`nav-link ${location.pathname === '/' ? 'active' : ''}`}>
                Storefront
              </Link>
            </>
          )}

          {isAuthenticated && user?.role === 'admin' && (
            <>
              <Link to="/admin" className={`nav-link ${isActive('/admin') ? 'active' : ''}`}>
                <Shield size={16} />
                <span>Admin Control</span>
              </Link>
              <Link to="/" className={`nav-link ${location.pathname === '/' ? 'active' : ''}`}>
                Storefront
              </Link>
            </>
          )}

          {isAuthenticated ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.88rem' }}>
                <User size={16} color="var(--primary)" />
                <span style={{ fontWeight: 700, color: 'var(--text-main)' }}>{user.full_name}</span>
                <span className={`badge ${roleBadgeClass}`} style={{ textTransform: 'uppercase' }}>
                  {user.role}
                </span>
              </div>
              <button
                onClick={handleLogout}
                className="btn btn-secondary"
                style={{ padding: '0.42rem 0.85rem', fontSize: '0.84rem' }}
                title="Logout"
              >
                <LogOut size={15} />
                <span>Logout</span>
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <Link to="/login" className="btn btn-secondary" style={{ padding: '0.45rem 1rem', fontSize: '0.88rem' }}>
                Sign In
              </Link>
              <Link to="/register" className="btn btn-primary" style={{ padding: '0.45rem 1rem', fontSize: '0.88rem' }}>
                Sign Up
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
