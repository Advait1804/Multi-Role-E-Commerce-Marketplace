import React from 'react';
import { AlertCircle, CheckCircle, AlertTriangle, Info, X } from 'lucide-react';

export const AlertBanner = ({ type = 'danger', message, details, onClose }) => {
  if (!message) return null;

  const iconMap = {
    danger: <AlertCircle size={20} className="alert-icon" />,
    warning: <AlertTriangle size={20} className="alert-icon" />,
    success: <CheckCircle size={20} className="alert-icon" />,
    info: <Info size={20} className="alert-icon" />,
  };

  return (
    <div className={`alert alert-${type}`}>
      {iconMap[type]}
      <div style={{ flex: 1 }}>
        <div style={{ fontWeight: 600 }}>{message}</div>
        {details && (
          <div style={{ marginTop: '0.25rem', fontSize: '0.85rem', opacity: 0.9 }}>
            {typeof details === 'string' ? details : JSON.stringify(details)}
          </div>
        )}
      </div>
      {onClose && (
        <button
          onClick={onClose}
          style={{ background: 'none', border: 'none', color: 'inherit', padding: '0.2rem' }}
        >
          <X size={16} />
        </button>
      )}
    </div>
  );
};

export default AlertBanner;
