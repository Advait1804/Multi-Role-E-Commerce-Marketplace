import React, { useState, useEffect } from 'react';
import { X, Upload, Cpu, Save } from 'lucide-react';
import { supplierService } from '../services/supplierService';
import { AlertBanner } from './AlertBanner';

export const SupplierProductModal = ({
  isOpen,
  onClose,
  onSaved,
  categories = [],
  initialProduct = null,
}) => {
  const isEditMode = Boolean(initialProduct);

  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [imageUrl, setImageUrl] = useState('');
  const [priceRupees, setPriceRupees] = useState('');
  const [stockQuantity, setStockQuantity] = useState('10');
  const [categoryId, setCategoryId] = useState('');
  const [isActive, setIsActive] = useState(true);

  const [uploading, setUploading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (isOpen) {
      setError(null);
      if (initialProduct) {
        setTitle(initialProduct.title || '');
        setDescription(initialProduct.description || '');
        setImageUrl(initialProduct.image_url || '');
        setPriceRupees(((initialProduct.unit_price_paise || 0) / 100).toFixed(2));
        setStockQuantity(String(initialProduct.stock_quantity ?? 0));
        setCategoryId(String(initialProduct.category_id || (categories[0]?.id ?? '')));
        setIsActive(Boolean(initialProduct.is_active));
      } else {
        setTitle('');
        setDescription('');
        setImageUrl('');
        setPriceRupees('');
        setStockQuantity('10');
        setCategoryId(String(categories[0]?.id ?? ''));
        setIsActive(true);
      }
    }
  }, [isOpen, initialProduct, categories]);

  if (!isOpen) return null;

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const res = await supplierService.uploadImage(file);
      if (res.success && res.data?.image_url) {
        setImageUrl(res.data.image_url);
      }
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to upload product photo.');
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    const parsedCategoryId = parseInt(categoryId, 10);
    const parsedStock = parseInt(stockQuantity, 10);

    if (!parsedCategoryId) {
      setError('Please select a category.');
      return;
    }
    if (isNaN(parsedStock) || parsedStock < 0) {
      setError('Stock quantity must be a non-negative integer.');
      return;
    }

    setSubmitting(true);
    try {
      if (isEditMode) {
        // Update product metadata (title, description, photo, category, stock, active)
        await supplierService.updateProduct(initialProduct.id, {
          title: title.trim(),
          description: description.trim() || null,
          image_url: imageUrl.trim() || null,
          category_id: parsedCategoryId,
          stock_quantity: parsedStock,
          is_active: isActive,
        });
      } else {
        // Convert Rupees input cleanly to integer paise
        const parsedRupees = Number(priceRupees);
        if (isNaN(parsedRupees) || parsedRupees <= 0) {
          setError('Product price must be greater than ₹0.');
          setSubmitting(false);
          return;
        }
        const pricePaise = Math.round(parsedRupees * 100);
        await supplierService.createProduct({
          title: title.trim(),
          description: description.trim() || null,
          image_url: imageUrl.trim() || null,
          category_id: parsedCategoryId,
          unit_price_paise: pricePaise,
          stock_quantity: parsedStock,
          is_active: isActive,
        });
      }

      onSaved();
      onClose();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Failed to save product.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
          <h2 style={{ fontSize: '1.3rem', fontWeight: 800, color: 'var(--primary)' }}>
            {isEditMode ? 'Edit Product Listing' : 'Add New Product'}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="btn btn-secondary"
            style={{ padding: '0.4rem' }}
            aria-label="Close modal"
          >
            <X size={18} />
          </button>
        </div>

        {error && <AlertBanner type="danger" message={error} onClose={() => setError(null)} />}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="prod-title">
              Product Name *
            </label>
            <input
              id="prod-title"
              type="text"
              required
              className="form-input"
              placeholder="e.g. STM32F411 BlackPill Development Board"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '1rem' }}>
            <div className="form-group">
              <label className="form-label" htmlFor="prod-category">
                Category *
              </label>
              <select
                id="prod-category"
                required
                className="form-input"
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
              >
                <option value="">Select category...</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            {!isEditMode && (
              <div className="form-group">
                <label className="form-label" htmlFor="prod-price">
                  Product Price (₹ INR) *
                </label>
                <input
                  id="prod-price"
                  type="number"
                  step="0.01"
                  min="0.01"
                  required
                  className="form-input"
                  placeholder="e.g. 200.00"
                  value={priceRupees}
                  onChange={(e) => setPriceRupees(e.target.value)}
                />
              </div>
            )}

            <div className="form-group">
              <label className="form-label" htmlFor="prod-stock">
                Stock Quantity *
              </label>
              <input
                id="prod-stock"
                type="number"
                min="0"
                required
                className="form-input"
                value={stockQuantity}
                onChange={(e) => setStockQuantity(e.target.value)}
              />
            </div>
          </div>

          {/* Product Photo Upload + URL + White Background Preview */}
          <div className="form-group">
            <label className="form-label">Product Photo</label>
            <div style={{ display: 'flex', gap: '1rem', alignItems: 'center', flexWrap: 'wrap' }}>
              <div
                className="product-image-frame"
                style={{ width: '96px', height: '96px', flexShrink: 0, padding: '0.4rem' }}
              >
                {imageUrl ? (
                  <img src={imageUrl} alt="Product preview" />
                ) : (
                  <Cpu size={34} color="#0f172a" />
                )}
              </div>

              <div style={{ flex: 1, minWidth: '220px', display: 'flex', flexDirection: 'column', gap: '0.55rem' }}>
                <label className="btn btn-secondary" style={{ width: 'fit-content', fontSize: '0.84rem', padding: '0.45rem 0.9rem' }}>
                  <Upload size={15} />
                  <span>{uploading ? 'Uploading photo...' : 'Upload Image File'}</span>
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp,image/gif,image/svg+xml"
                    onChange={handleFileUpload}
                    style={{ display: 'none' }}
                    disabled={uploading}
                  />
                </label>

                <input
                  id="prod-image-url"
                  type="text"
                  className="form-input"
                  placeholder="Or paste photo URL (https://... or /api/v1/uploads/...)"
                  value={imageUrl}
                  onChange={(e) => setImageUrl(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="prod-desc">
              Product Description *
            </label>
            <textarea
              id="prod-desc"
              rows={4}
              required
              className="form-input"
              placeholder="Technical specifications, pinout, input voltage, package contents..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1.5rem' }}>
            <input
              id="prod-active"
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
            />
            <label htmlFor="prod-active" style={{ fontSize: '0.9rem', fontWeight: 600 }}>
              Active on public storefront
            </label>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
            <button type="button" onClick={onClose} className="btn btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={submitting || uploading} className="btn btn-primary">
              <Save size={16} />
              <span>{submitting ? 'Saving...' : isEditMode ? 'Save Changes' : 'Publish Product'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
