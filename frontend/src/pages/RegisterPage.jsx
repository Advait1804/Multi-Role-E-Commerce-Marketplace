import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Cpu, UserPlus } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { AlertBanner } from '../components/AlertBanner';

export const RegisterPage = () => {
  const [role, setRole] = useState('customer');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [companyName, setCompanyName] = useState('');
  const [taxId, setTaxId] = useState('');

  const [error, setError] = useState(null);
  const [successMessage, setSuccessMessage] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setSuccessMessage(null);
    setIsSubmitting(true);

    const payload = {
      email,
      password,
      full_name: fullName,
      role,
    };

    if (role === 'supplier') {
      payload.supplier_profile = {
        company_name: companyName,
        tax_id: taxId,
      };
    }

    try {
      const res = await register(payload);
      if (res.success) {
        if (role === 'supplier') {
          setSuccessMessage(
            'Supplier registration received! Your account is pending admin approval. You can sign in once approved.'
          );
        } else {
          setSuccessMessage('Registration successful! Redirecting to sign in...');
          setTimeout(() => navigate('/login'), 1500);
        }
      }
    } catch (err) {
      setError(err.response?.data?.error?.message || err.message || 'Registration failed.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      style={{
        minHeight: '80vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '2.5rem 1rem',
      }}
    >
      <div className="card" style={{ width: '100%', maxWidth: '480px', padding: '2.25rem', borderColor: 'var(--border-neon)' }}>
        <div style={{ textAlign: 'center', marginBottom: '1.75rem' }}>
          <div
            style={{
              display: 'inline-flex',
              padding: '0.8rem',
              borderRadius: 'var(--radius-lg)',
              backgroundColor: 'var(--primary-light)',
              border: '1px solid var(--border-neon)',
              color: 'var(--primary)',
              marginBottom: '1rem',
              boxShadow: 'var(--shadow-neon)',
            }}
          >
            <Cpu size={32} />
          </div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 800 }}>Create an Account</h1>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginTop: '0.25rem' }}>
            Join VoltMart as a Customer or Verified Supplier
          </p>
        </div>

        {error && <AlertBanner type="danger" message={error} onClose={() => setError(null)} />}
        {successMessage && <AlertBanner type="success" message={successMessage} />}

        <div
          style={{
            display: 'flex',
            gap: '0.5rem',
            marginBottom: '1.5rem',
            background: 'var(--bg-input)',
            padding: '0.35rem',
            borderRadius: 'var(--radius-md)',
            border: '1px solid var(--border-color)',
          }}
        >
          <button
            type="button"
            onClick={() => setRole('customer')}
            className="btn"
            style={{
              flex: 1,
              padding: '0.52rem',
              fontSize: '0.88rem',
              backgroundColor: role === 'customer' ? 'var(--primary)' : 'transparent',
              color: role === 'customer' ? '#030712' : 'var(--text-muted)',
              boxShadow: role === 'customer' ? 'var(--shadow-neon)' : 'none',
            }}
          >
            Customer
          </button>
          <button
            type="button"
            onClick={() => setRole('supplier')}
            className="btn"
            style={{
              flex: 1,
              padding: '0.52rem',
              fontSize: '0.88rem',
              backgroundColor: role === 'supplier' ? 'var(--primary)' : 'transparent',
              color: role === 'supplier' ? '#030712' : 'var(--text-muted)',
              boxShadow: role === 'supplier' ? 'var(--shadow-neon)' : 'none',
            }}
          >
            Supplier
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="fullName">
              Full Name
            </label>
            <input
              id="fullName"
              type="text"
              required
              className="form-input"
              placeholder="e.g. Advait Patel"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="email">
              Email Address
            </label>
            <input
              id="email"
              type="email"
              required
              className="form-input"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="password">
              Password
            </label>
            <input
              id="password"
              type="password"
              required
              className="form-input"
              placeholder="At least 8 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          {role === 'supplier' && (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="companyName">
                  Company / Business Name
                </label>
                <input
                  id="companyName"
                  type="text"
                  required
                  className="form-input"
                  placeholder="e.g. Acme Semiconductors Pvt Ltd"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="taxId">
                  Tax ID / GSTIN
                </label>
                <input
                  id="taxId"
                  type="text"
                  required
                  className="form-input"
                  placeholder="e.g. 27AABCU9603R1ZM"
                  value={taxId}
                  onChange={(e) => setTaxId(e.target.value)}
                />
              </div>
            </>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="btn btn-primary"
            style={{ width: '100%', marginTop: '0.75rem' }}
          >
            {isSubmitting ? (
              'Creating account...'
            ) : (
              <>
                <UserPlus size={18} /> Register as {role === 'supplier' ? 'Supplier' : 'Customer'}
              </>
            )}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '1.75rem', fontSize: '0.9rem', color: 'var(--text-muted)' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--primary)', fontWeight: 700 }}>
            Sign in
          </Link>
        </div>
      </div>
    </div>
  );
};
