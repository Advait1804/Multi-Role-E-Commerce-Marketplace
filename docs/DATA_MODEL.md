# Database Data Model and Schema Specification

This document defines the complete MySQL 8 relational schema for the multi-role electronics e-commerce marketplace.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| SUPPLIER_PROFILES : "extends (supplier role)"
    USERS ||--o| CARTS : "owns"
    USERS ||--o{ ORDERS : "places"
    USERS ||--o{ AUDIT_LOGS : "triggers"
    USERS ||--o{ ERROR_LOGS : "associates"
    USERS ||--o{ PRICE_HISTORY : "initiates"

    SUPPLIER_PROFILES ||--o{ PRODUCTS : "owns and manages"
    CATEGORIES ||--o{ PRODUCTS : "categorizes"
    
    PRODUCTS ||--o{ PRICE_HISTORY : "records edits"
    PRODUCTS ||--o{ CART_ITEMS : "referenced in live carts"
    PRODUCTS ||--o{ ORDER_ITEMS : "snapshots at checkout"

    CARTS ||--o{ CART_ITEMS : "contains"
    ORDERS ||--o{ ORDER_ITEMS : "contains"
    ORDERS ||--o| PAYMENTS : "settles"

    USERS {
        BIGINT id PK
        VARCHAR email UK
        VARCHAR password_hash
        VARCHAR full_name
        ENUM role "customer, supplier, admin"
        BOOLEAN is_active
        DATETIME created_at
        DATETIME updated_at
    }

    SUPPLIER_PROFILES {
        BIGINT id PK
        BIGINT user_id FK, UK
        VARCHAR company_name
        VARCHAR tax_id
        ENUM status "pending, approved, rejected, suspended"
        BIGINT approved_by FK
        DATETIME approved_at
        DATETIME created_at
        DATETIME updated_at
    }

    CATEGORIES {
        BIGINT id PK
        VARCHAR name
        VARCHAR slug UK
        TEXT description
        BOOLEAN is_active
        DATETIME created_at
        DATETIME updated_at
    }

    PRODUCTS {
        BIGINT id PK
        BIGINT supplier_id FK
        BIGINT category_id FK
        VARCHAR title
        TEXT description
        BIGINT unit_price_paise
        INT stock_quantity
        BOOLEAN is_active
        BOOLEAN is_deleted
        DATETIME created_at
        DATETIME updated_at
    }

    PRICE_HISTORY {
        BIGINT id PK
        BIGINT product_id FK
        BIGINT old_price_paise
        BIGINT new_price_paise
        BIGINT changed_by FK
        DATETIME changed_at
    }

    CARTS {
        BIGINT id PK
        BIGINT customer_id FK, UK
        DATETIME created_at
        DATETIME updated_at
    }

    CART_ITEMS {
        BIGINT id PK
        BIGINT cart_id FK
        BIGINT product_id FK
        INT quantity
        DATETIME created_at
        DATETIME updated_at
    }

    ORDERS {
        BIGINT id PK
        BIGINT customer_id FK
        ENUM status "pending, paid, cancelled, fulfilled"
        BIGINT total_amount_paise
        DATETIME created_at
        DATETIME updated_at
    }

    ORDER_ITEMS {
        BIGINT id PK
        BIGINT order_id FK
        BIGINT product_id FK
        INT quantity
        BIGINT unit_price_paise
        BIGINT line_total_paise
        DATETIME created_at
    }

    PAYMENTS {
        BIGINT id PK
        BIGINT order_id FK, UK
        VARCHAR transaction_reference UK
        VARCHAR provider
        ENUM status "initiated, success, failed, refunded"
        BIGINT amount_paise
        VARCHAR payment_method
        JSON gateway_response
        DATETIME created_at
        DATETIME updated_at
    }

    AUDIT_LOGS {
        BIGINT id PK
        BIGINT user_id FK
        VARCHAR action
        VARCHAR entity_type
        BIGINT entity_id
        BOOLEAN needs_review
        JSON metadata
        DATETIME created_at
    }

    ERROR_LOGS {
        BIGINT id PK
        VARCHAR request_id
        VARCHAR endpoint
        VARCHAR method
        INT status_code
        VARCHAR error_code
        TEXT error_message
        TEXT stack_trace
        BIGINT user_id FK
        DATETIME created_at
    }
```

---

## 2. MySQL 8 Schema DDL (Production Ready)

All tables use the `InnoDB` storage engine with `utf8mb4` character set and `utf8mb4_unicode_ci` collation.

```sql
-- Disable foreign key checks during initialization
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------------------------------------------------------
-- 1. USERS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role ENUM('customer', 'supplier', 'admin') NOT NULL DEFAULT 'customer',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_email (email),
    INDEX idx_users_role (role),
    INDEX idx_users_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2. SUPPLIER PROFILES TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS supplier_profiles (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    company_name VARCHAR(200) NOT NULL,
    tax_id VARCHAR(50) NOT NULL,
    status ENUM('pending', 'approved', 'rejected', 'suspended') NOT NULL DEFAULT 'pending',
    approved_by BIGINT UNSIGNED NULL,
    approved_at DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_supplier_profiles_user_id (user_id),
    INDEX idx_supplier_profiles_status (status),
    CONSTRAINT fk_supplier_profiles_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_supplier_profiles_approver FOREIGN KEY (approved_by) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 3. CATEGORIES TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(120) NOT NULL,
    description TEXT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_categories_slug (slug),
    INDEX idx_categories_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 4. PRODUCTS TABLE
-- Stored in integer paise (e.g. Rs 200.00 = 20000 paise).
-- Soft delete only (is_deleted = 1). Hard delete is prevented.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    supplier_id BIGINT UNSIGNED NOT NULL,
    category_id BIGINT UNSIGNED NOT NULL,
    title VARCHAR(255) NOT NULL,
    description TEXT NULL,
    image_url TEXT NULL,
    unit_price_paise BIGINT UNSIGNED NOT NULL,
    stock_quantity INT UNSIGNED NOT NULL DEFAULT 0,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    is_deleted TINYINT(1) NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_products_supplier (supplier_id, is_deleted),
    INDEX idx_products_category (category_id, is_active, is_deleted),
    INDEX idx_products_price (unit_price_paise),
    CONSTRAINT fk_products_supplier FOREIGN KEY (supplier_id) REFERENCES supplier_profiles (id) ON DELETE RESTRICT,
    CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 5. PRICE HISTORY TABLE
-- Immutable log of all product price mutations.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS price_history (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    product_id BIGINT UNSIGNED NOT NULL,
    old_price_paise BIGINT UNSIGNED NOT NULL,
    new_price_paise BIGINT UNSIGNED NOT NULL,
    changed_by BIGINT UNSIGNED NOT NULL,
    changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_price_history_product_date (product_id, changed_at DESC),
    INDEX idx_price_history_changer (changed_by),
    CONSTRAINT fk_price_history_product FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE RESTRICT,
    CONSTRAINT fk_price_history_user FOREIGN KEY (changed_by) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 6. CARTS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS carts (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_carts_customer_id (customer_id),
    CONSTRAINT fk_carts_customer FOREIGN KEY (customer_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 7. CART ITEMS TABLE
-- Stores quantity only; unit_price is resolved dynamically from products table.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cart_items (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    cart_id BIGINT UNSIGNED NOT NULL,
    product_id BIGINT UNSIGNED NOT NULL,
    quantity INT UNSIGNED NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_cart_items_cart_product (cart_id, product_id),
    CONSTRAINT fk_cart_items_cart FOREIGN KEY (cart_id) REFERENCES carts (id) ON DELETE CASCADE,
    CONSTRAINT fk_cart_items_product FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 8. ORDERS TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    customer_id BIGINT UNSIGNED NOT NULL,
    status ENUM('pending', 'paid', 'cancelled', 'fulfilled') NOT NULL DEFAULT 'pending',
    total_amount_paise BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_orders_customer_date (customer_id, created_at DESC),
    INDEX idx_orders_status (status),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 9. ORDER ITEMS TABLE
-- Immutable snapshot of prices at the moment the order is committed.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_items (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT UNSIGNED NOT NULL,
    product_id BIGINT UNSIGNED NOT NULL,
    quantity INT UNSIGNED NOT NULL,
    unit_price_paise BIGINT UNSIGNED NOT NULL,
    line_total_paise BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_order_items_order (order_id),
    INDEX idx_order_items_product (product_id),
    CONSTRAINT fk_order_items_order FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE RESTRICT,
    CONSTRAINT fk_order_items_product FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 10. PAYMENTS TABLE (MOCK GATEWAY INTEGRATION)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS payments (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT UNSIGNED NOT NULL,
    transaction_reference VARCHAR(100) NOT NULL,
    provider VARCHAR(50) NOT NULL DEFAULT 'mock_gateway',
    status ENUM('initiated', 'success', 'failed', 'refunded') NOT NULL DEFAULT 'initiated',
    amount_paise BIGINT UNSIGNED NOT NULL,
    payment_method VARCHAR(50) NOT NULL DEFAULT 'card',
    gateway_response JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_payments_order_id (order_id),
    UNIQUE KEY uq_payments_tx_ref (transaction_reference),
    INDEX idx_payments_status (status),
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 11. AUDIT LOGS TABLE
-- Tracks high-value operational actions and price changes > 50%.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NULL,
    action VARCHAR(64) NOT NULL,
    entity_type VARCHAR(64) NOT NULL,
    entity_id BIGINT UNSIGNED NOT NULL,
    needs_review TINYINT(1) NOT NULL DEFAULT 0,
    metadata JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_logs_review (needs_review, created_at DESC),
    INDEX idx_audit_logs_entity (entity_type, entity_id),
    INDEX idx_audit_logs_user (user_id),
    CONSTRAINT fk_audit_logs_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 12. ERROR LOGS TABLE
-- Runtime error capture for production debugging and monitoring.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS error_logs (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    request_id VARCHAR(64) NOT NULL,
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(10) NOT NULL,
    status_code INT NOT NULL,
    error_code VARCHAR(64) NOT NULL,
    error_message TEXT NOT NULL,
    stack_trace MEDIUMTEXT NULL,
    user_id BIGINT UNSIGNED NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_error_logs_created (created_at DESC),
    INDEX idx_error_logs_code (error_code),
    INDEX idx_error_logs_request (request_id),
    CONSTRAINT fk_error_logs_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Re-enable foreign key checks
SET FOREIGN_KEY_CHECKS = 1;
```

---

## 3. Schema Invariants & Design Principles

### 3.1 Financial Storage & Server-Side Precision
- **Units**: All columns with monetary meaning (`unit_price_paise`, `line_total_paise`, `total_amount_paise`, `amount_paise`, `old_price_paise`, `new_price_paise`) are declared as `BIGINT UNSIGNED`.
- **Integrity**: `line_total_paise` in `order_items` must strictly equal `unit_price_paise * quantity`. Computed server-side within the checkout transaction.

### 3.2 Dynamic Cart vs Immutable Orders
- `cart_items` does **not** store a `price` column. Every retrieval computes line totals by joining against `products.unit_price_paise`. If a supplier updates a price, all active carts reflect the new price immediately on the next fetch.
- `order_items` captures an immutable snapshot: `unit_price_paise` and `line_total_paise` are permanently persisted at the time of checkout. Once created, orders and order items are never updated when product prices change.

### 3.3 Soft Delete Semantics
- Suppliers cannot hard-delete products because historical orders, price history, and audit records hold foreign key references (`ON DELETE RESTRICT`).
- Deletion is achieved via `products.is_deleted = 1`. Filter queries on customer-facing catalog endpoints enforce `WHERE is_deleted = 0 AND is_active = 1`.

### 3.4 Concurrency & Checkout Locking Semantics
- During the checkout transaction, the system executes:
  ```sql
  SELECT id, unit_price_paise, stock_quantity, is_active, is_deleted
  FROM products
  WHERE id IN (:product_ids)
  FOR UPDATE;
  ```
- This acquires pessimistic row-level exclusive locks on all relevant product rows, preventing race conditions where another transaction updates price or decrements stock before the current checkout completes.
