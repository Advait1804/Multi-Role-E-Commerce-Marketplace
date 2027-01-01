import React from 'react';
import { Link, Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';

export const ProtectedRoute = ({ children, allowedRoles = [] }) => {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', padding: '4rem' }}>
        <div style={{ fontWeight: 700, color: 'var(--primary)' }}>Loading session...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (allowedRoles.length > 0 && !allowedRoles.includes(user.role)) {
    const fallback =
      user.role === 'admin' ? '/admin' : user.role === 'supplier' ? '/supplier' : '/';
    return (
      <div className="container" style={{ padding: '4rem 1.5rem', textAlign: 'center' }}>
        <div className="card" style={{ maxWidth: '500px', margin: '0 auto', padding: '2.5rem', borderColor: 'var(--danger)' }}>
          <h2 style={{ fontSize: '1.75rem', color: 'var(--danger)', marginBottom: '0.85rem' }}>
            403 &mdash; Access Denied
          </h2>
          <p style={{ color: 'var(--text-muted)', marginBottom: '1.5rem' }}>
            Your account role (<strong style={{ color: 'var(--text-main)' }}>{user.role}</strong>) does not have permission to access this view.
          </p>
          <Link to={fallback} className="btn btn-primary">
            Return to Your Workspace
          </Link>
        </div>
      </div>
    );
  }

  return children;
};
