import React from 'react';

export const Footer = () => {
  return (
    <footer
      style={{
        backgroundColor: '#000000',
        color: '#94a3b8',
        padding: '2.25rem 0',
        marginTop: 'auto',
        borderTop: '1px solid var(--border-neon)',
        fontSize: '0.88rem',
      }}
    >
      <div
        className="container"
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '1rem',
        }}
      >
        <div>
          <strong style={{ color: 'var(--primary)' }}>VoltMart Marketplace</strong> &copy; {new Date().getFullYear()}. All rights reserved.
        </div>
        <div>Multi-Role Electronics Platform &bull; Black & Neon Edition</div>
      </div>
    </footer>
  );
};
