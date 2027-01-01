# REST API Contract Specification

This document details every REST endpoint for the electronics e-commerce marketplace, including required roles, request/response JSON schemas adhering to the standard envelope, and domain-specific error codes.

---

## 1. Global Conventions & Standard Response Schemas

All endpoints respond with `application/json; charset=utf-8`.

### 1.1 Success Envelope
```json
{
  "success": true,
  "data": {},
  "message": "Optional message",
  "meta": {
    "page": 1,
    "limit": 20,
    "total": 100
  }
}
```

### 1.2 Error Envelope
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE_STRING",
    "message": "Human-readable explanation.",
    "details": {}
  }
}
```

---

## 2. Authentication & Identity (`/api/v1/auth`)

### 2.1 Register User
- **Method**: `POST`
- **Path**: `/api/v1/auth/register`
- **Required Role**: `Public` (Unauthenticated)
- **Description**: Registers a customer or supplier. Admin accounts cannot be registered via this endpoint. Suppliers start in `pending` status.
- **Request Body**:
  ```json
  {
    "email": "supplier@acme.com",
    "password": "StrongPassword123!",
    "full_name": "Acme Electronics Rep",
    "role": "supplier",
    "supplier_profile": {
      "company_name": "Acme Electronics Pvt Ltd",
      "tax_id": "GSTIN123456789"
    }
  }
  ```
  *(Note: `supplier_profile` is mandatory if `role == "supplier"`, forbidden if `role == "customer"`).*
- **Response `201 Created`**:
  ```json
  {
    "success": true,
    "data": {
      "user_id": 14,
      "email": "supplier@acme.com",
      "full_name": "Acme Electronics Rep",
      "role": "supplier",
      "supplier_status": "pending"
    },
    "message": "Account created. Supplier approval is pending admin review."
  }
  ```
- **Error Codes**:
  - `400 validation_error`: Missing fields, invalid email format, weak password, or attempting `role: "admin"`.
  - `409 conflict`: Email address already registered.

---

### 2.2 Login User
- **Method**: `POST`
- **Path**: `/api/v1/auth/login`
- **Required Role**: `Public`
- **Request Body**:
  ```json
  {
    "email": "customer@example.com",
    "password": "StrongPassword123!"
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGciOi...",
      "refresh_token": "eyJhbGciOi...",
      "token_type": "Bearer",
      "expires_in": 3600,
      "user": {
        "id": 12,
        "email": "customer@example.com",
        "full_name": "John Doe",
        "role": "customer"
      }
    }
  }
  ```
- **Error Codes**:
  - `401 unauthorized`: Invalid email or password.
  - `403 forbidden`: Account is deactivated (`is_active = 0`).

---

### 2.3 Refresh Access Token
- **Method**: `POST`
- **Path**: `/api/v1/auth/refresh`
- **Required Role**: `Public`
- **Request Body**:
  ```json
  {
    "refresh_token": "eyJhbGciOi..."
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "access_token": "eyJhbGciOi...",
      "token_type": "Bearer",
      "expires_in": 3600
    }
  }
  ```
- **Error Codes**:
  - `401 unauthorized`: Refresh token expired or revoked.

---

### 2.4 Get Current User Profile
- **Method**: `GET`
- **Path**: `/api/v1/auth/me`
- **Required Role**: Any Authenticated User (`customer`, `supplier`, `admin`)
- **Headers**: `Authorization: Bearer <access_token>`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "id": 14,
      "email": "supplier@acme.com",
      "full_name": "Acme Electronics Rep",
      "role": "supplier",
      "supplier_profile": {
        "id": 5,
        "company_name": "Acme Electronics Pvt Ltd",
        "tax_id": "GSTIN123456789",
        "status": "pending"
      }
    }
  }
  ```
- **Error Codes**:
  - `401 unauthorized`: Missing or invalid token.

---

## 3. Customer Catalog (`/api/v1/products`, `/api/v1/categories`)

### 3.1 List Categories
- **Method**: `GET`
- **Path**: `/api/v1/categories`
- **Required Role**: `Public`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 1,
        "name": "Microcontrollers",
        "slug": "microcontrollers",
        "description": "Dev boards and ICs"
      }
    ]
  }
  ```

---

### 3.2 Browse & Search Products
- **Method**: `GET`
- **Path**: `/api/v1/products`
- **Required Role**: `Public`
- **Query Parameters**:
  - `category_id` (optional): integer
  - `search` (optional): string
  - `page` (optional, default: 1): integer
  - `limit` (optional, default: 20): integer
- **Filtering Rules**: Returns only products where `is_active = 1` and `is_deleted = 0` belonging to approved suppliers.
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 101,
        "title": "ESP32-WROOM-32D Development Board",
        "description": "Dual-core WiFi and Bluetooth MCU module",
        "category_id": 1,
        "supplier_company_name": "Acme Electronics Pvt Ltd",
        "unit_price_paise": 45000,
        "stock_quantity": 120
      }
    ],
    "meta": {
      "page": 1,
      "limit": 20,
      "total": 1
    }
  }
  ```

---

### 3.3 Get Product Detail
- **Method**: `GET`
- **Path**: `/api/v1/products/{id}`
- **Required Role**: `Public`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "id": 101,
      "title": "ESP32-WROOM-32D Development Board",
      "description": "Dual-core WiFi and Bluetooth MCU module",
      "category_id": 1,
      "unit_price_paise": 45000,
      "stock_quantity": 120,
      "is_in_stock": true
    }
  }
  ```
- **Error Codes**:
  - `404 not_found`: Product does not exist or has been soft-deleted.

---

## 4. Customer Cart Management (`/api/v1/cart`)

Pricing is never stored in the cart table; it is evaluated dynamically on every fetch against current product prices.

### 4.1 Get Current Cart
- **Method**: `GET`
- **Path**: `/api/v1/cart`
- **Required Role**: `customer`
- **Headers**: `Authorization: Bearer <access_token>`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "items": [
        {
          "product_id": 101,
          "title": "ESP32-WROOM-32D Development Board",
          "quantity": 2,
          "unit_price_paise": 45000,
          "line_total_paise": 90000,
          "available_stock": 120,
          "is_available": true
        }
      ],
      "total_amount_paise": 90000,
      "total_item_count": 2
    }
  }
  ```

---

### 4.2 Add Item to Cart
- **Method**: `POST`
- **Path**: `/api/v1/cart/items`
- **Required Role**: `customer`
- **Request Body**:
  ```json
  {
    "product_id": 101,
    "quantity": 2
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "product_id": 101,
      "quantity": 2,
      "unit_price_paise": 45000,
      "line_total_paise": 90000
    },
    "message": "Item added to cart."
  }
  ```
- **Error Codes**:
  - `400 validation_error`: Quantity must be an integer greater than 0.
  - `404 not_found`: Product does not exist or is soft-deleted.
  - `422 insufficient_stock`: Requested quantity exceeds available stock.

---

### 4.3 Update Cart Item Quantity
- **Method**: `PUT`
- **Path**: `/api/v1/cart/items/{product_id}`
- **Required Role**: `customer`
- **Request Body**:
  ```json
  {
    "quantity": 5
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "product_id": 101,
      "quantity": 5,
      "unit_price_paise": 45000,
      "line_total_paise": 225000
    }
  }
  ```
- **Error Codes**:
  - `404 not_found`: Item not present in cart.
  - `422 insufficient_stock`: Quantity exceeds current stock.

---

### 4.4 Remove Item from Cart
- **Method**: `DELETE`
- **Path**: `/api/v1/cart/items/{product_id}`
- **Required Role**: `customer`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "message": "Item removed from cart."
  }
  ```

---

### 4.5 Clear Cart
- **Method**: `DELETE`
- **Path**: `/api/v1/cart`
- **Required Role**: `customer`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "message": "Cart cleared successfully."
  }
  ```

---

## 5. Checkout & Orders (`/api/v1/orders`)

### 5.1 Execute Checkout (Concurrency Guarded)
- **Method**: `POST`
- **Path**: `/api/v1/orders/checkout`
- **Required Role**: `customer`
- **Headers**: `Authorization: Bearer <access_token>`
- **Description**: Re-prices items inside an ACID transaction with pessimistic row-level locks (`SELECT ... FOR UPDATE`).
- **Request Body**:
  ```json
  {
    "expected_total_paise": 90000,
    "payment_method": "card",
    "mock_payment_status": "success"
  }
  ```
  *(Note: `mock_payment_status` is passed to the MockPaymentService to simulate success/failure).*
- **Response `201 Created`**:
  ```json
  {
    "success": true,
    "data": {
      "order_id": 501,
      "status": "paid",
      "total_amount_paise": 90000,
      "transaction_reference": "TX-MOCK-1730912345",
      "items": [
        {
          "product_id": 101,
          "title": "ESP32-WROOM-32D Development Board",
          "quantity": 2,
          "unit_price_paise": 45000,
          "line_total_paise": 90000
        }
      ],
      "created_at": "2026-11-06T19:30:00Z"
    },
    "message": "Order created and paid successfully."
  }
  ```
- **Specialized Error Codes**:
  - `409 price_changed`:
    ```json
    {
      "success": false,
      "error": {
        "code": "price_changed",
        "message": "Item prices have changed since you loaded your cart. Please review your updated total before proceeding.",
        "details": {
          "expected_total_paise": 90000,
          "new_total_paise": 110000,
          "changed_items": [
            {
              "product_id": 101,
              "old_unit_price_paise": 45000,
              "new_unit_price_paise": 55000
            }
          ]
        }
      }
    }
    ```
  - `422 insufficient_stock`:
    ```json
    {
      "success": false,
      "error": {
        "code": "insufficient_stock",
        "message": "One or more items in your cart do not have sufficient stock.",
        "details": {
          "product_id": 101,
          "requested_quantity": 5,
          "available_stock": 2
        }
      }
    }
    ```
  - `402 payment_failed`:
    ```json
    {
      "success": false,
      "error": {
        "code": "payment_failed",
        "message": "Payment authorization failed. The transaction was rolled back."
      }
    }
    ```

---

### 5.2 List Customer Orders
- **Method**: `GET`
- **Path**: `/api/v1/orders`
- **Required Role**: `customer`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "order_id": 501,
        "status": "paid",
        "total_amount_paise": 90000,
        "item_count": 2,
        "created_at": "2026-11-06T19:30:00Z"
      }
    ]
  }
  ```

---

### 5.3 Get Order Detail (Snapshotted Prices)
- **Method**: `GET`
- **Path**: `/api/v1/orders/{id}`
- **Required Role**: `customer` (must own the order) or `admin`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "order_id": 501,
      "status": "paid",
      "total_amount_paise": 90000,
      "payment": {
        "status": "success",
        "provider": "mock_gateway",
        "transaction_reference": "TX-MOCK-1730912345"
      },
      "items": [
        {
          "product_id": 101,
          "title": "ESP32-WROOM-32D Development Board",
          "quantity": 2,
          "unit_price_paise": 45000,
          "line_total_paise": 90000
        }
      ],
      "created_at": "2026-11-06T19:30:00Z"
    }
  }
  ```
- **Error Codes**:
  - `403 forbidden`: Order belongs to a different customer.
  - `404 not_found`: Order does not exist.

---

## 6. Supplier Endpoints (`/api/v1/supplier`)

Suppliers can only view, edit, and soft-delete their own goods.

### 6.1 Get Supplier Profile
- **Method**: `GET`
- **Path**: `/api/v1/supplier/profile`
- **Required Role**: `supplier`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "supplier_profile_id": 5,
      "company_name": "Acme Electronics Pvt Ltd",
      "tax_id": "GSTIN123456789",
      "status": "approved"
    }
  }
  ```

---

### 6.2 List Supplier Products
- **Method**: `GET`
- **Path**: `/api/v1/supplier/products`
- **Required Role**: `supplier`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 101,
        "title": "ESP32-WROOM-32D Development Board",
        "category_id": 1,
        "unit_price_paise": 45000,
        "stock_quantity": 120,
        "is_active": true,
        "is_deleted": false,
        "created_at": "2026-11-06T10:00:00Z"
      }
    ]
  }
  ```

---

### 6.3 Create Product
- **Method**: `POST`
- **Path**: `/api/v1/supplier/products`
- **Required Role**: `supplier` (must be `approved`)
- **Request Body**:
  ```json
  {
    "category_id": 1,
    "title": "Raspberry Pi Pico W",
    "description": "RP2040 microcontroller with wireless connectivity",
    "unit_price_paise": 55000,
    "stock_quantity": 50,
    "is_active": true
  }
  ```
- **Response `201 Created`**:
  ```json
  {
    "success": true,
    "data": {
      "id": 102,
      "title": "Raspberry Pi Pico W",
      "unit_price_paise": 55000,
      "stock_quantity": 50,
      "is_active": true
    },
    "message": "Product listed successfully."
  }
  ```
- **Error Codes**:
  - `403 supplier_pending`: Supplier status is pending approval.
  - `400 validation_error`: Invalid fields, negative stock, or unit_price_paise <= 0.

---

### 6.4 Update Product Metadata & Stock
- **Method**: `PUT`
- **Path**: `/api/v1/supplier/products/{id}`
- **Required Role**: `supplier` (must own product)
- **Request Body**:
  ```json
  {
    "title": "Raspberry Pi Pico W (Updated)",
    "description": "Updated description",
    "stock_quantity": 75,
    "is_active": true
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "id": 102,
      "title": "Raspberry Pi Pico W (Updated)",
      "stock_quantity": 75,
      "is_active": true
    }
  }
  ```
- **Error Codes**:
  - `403 forbidden`: Product is owned by a different supplier.
  - `404 not_found`: Product does not exist or is soft-deleted.

---

### 6.5 Update Product Unit Price (With Audit Trigger)
- **Method**: `PUT`
- **Path**: `/api/v1/supplier/products/{id}/price`
- **Required Role**: `supplier` (must own product)
- **Description**: Mutates product price, inserts `price_history`. If percentage change $\ge 50\%$, creates an `audit_logs` record with `needs_review = true`.
- **Request Body**:
  ```json
  {
    "new_unit_price_paise": 85000
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "product_id": 102,
      "old_unit_price_paise": 55000,
      "new_unit_price_paise": 85000,
      "percent_change": 54.55,
      "audit_flagged": true
    },
    "message": "Product price updated successfully."
  }
  ```
- **Error Codes**:
  - `400 validation_error`: `new_unit_price_paise` must be an integer greater than 0.
  - `403 forbidden`: Product belongs to another supplier.
  - `404 not_found`: Product not found or soft-deleted.

---

### 6.6 Soft Delete Product
- **Method**: `DELETE`
- **Path**: `/api/v1/supplier/products/{id}`
- **Required Role**: `supplier` (must own product)
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "message": "Product has been soft-deleted and removed from catalog."
  }
  ```
- **Error Codes**:
  - `403 forbidden`: Not the owning supplier.
  - `404 not_found`: Product not found.

---

## 7. Admin Observability & Governance (`/api/v1/admin`)

### 7.1 List Users
- **Method**: `GET`
- **Path**: `/api/v1/admin/users`
- **Required Role**: `admin`
- **Query Parameters**: `role` (optional), `page`, `limit`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 12,
        "email": "customer@example.com",
        "full_name": "John Doe",
        "role": "customer",
        "is_active": true,
        "created_at": "2026-11-05T12:00:00Z"
      }
    ]
  }
  ```

---

### 7.2 List & Filter Suppliers
- **Method**: `GET`
- **Path**: `/api/v1/admin/suppliers`
- **Required Role**: `admin`
- **Query Parameters**: `status` (e.g. `pending`, `approved`, `suspended`)
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "supplier_profile_id": 5,
        "user_id": 14,
        "company_name": "Acme Electronics Pvt Ltd",
        "tax_id": "GSTIN123456789",
        "status": "pending",
        "applicant_name": "Acme Electronics Rep",
        "applicant_email": "supplier@acme.com",
        "created_at": "2026-11-06T18:00:00Z"
      }
    ]
  }
  ```

---

### 7.3 Approve / Reject / Suspend Supplier
- **Method**: `PUT`
- **Path**: `/api/v1/admin/suppliers/{id}/approval`
- **Required Role**: `admin`
- **Request Body**:
  ```json
  {
    "status": "approved"
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": {
      "supplier_profile_id": 5,
      "status": "approved",
      "approved_by": 1,
      "approved_at": "2026-11-06T19:35:00Z"
    },
    "message": "Supplier approved."
  }
  ```
- **Error Codes**:
  - `400 validation_error`: Status must be one of `approved`, `rejected`, `suspended`.
  - `404 not_found`: Supplier profile not found.

---

### 7.4 Monitor All Products
- **Method**: `GET`
- **Path**: `/api/v1/admin/products`
- **Required Role**: `admin`
- **Query Parameters**: `supplier_id`, `is_deleted`, `is_active`, `page`, `limit`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 101,
        "title": "ESP32-WROOM-32D Development Board",
        "supplier_company": "Acme Electronics Pvt Ltd",
        "unit_price_paise": 45000,
        "stock_quantity": 120,
        "is_active": true,
        "is_deleted": false
      }
    ]
  }
  ```

---

### 7.5 Monitor All Orders
- **Method**: `GET`
- **Path**: `/api/v1/admin/orders`
- **Required Role**: `admin`
- **Query Parameters**: `status`, `page`, `limit`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "order_id": 501,
        "customer_email": "customer@example.com",
        "status": "paid",
        "total_amount_paise": 90000,
        "created_at": "2026-11-06T19:30:00Z"
      }
    ]
  }
  ```

---

### 7.6 View Audit Logs
- **Method**: `GET`
- **Path**: `/api/v1/admin/audit-logs`
- **Required Role**: `admin`
- **Query Parameters**: `entity_type`, `needs_review`, `page`, `limit`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 901,
        "user_id": 14,
        "action": "price_update",
        "entity_type": "product",
        "entity_id": 102,
        "needs_review": true,
        "metadata": {
          "old_price_paise": 55000,
          "new_price_paise": 85000,
          "percent_change": 54.55
        },
        "created_at": "2026-11-06T19:32:00Z"
      }
    ]
  }
  ```

---

### 7.7 View Flagged Price Changes
- **Method**: `GET`
- **Path**: `/api/v1/admin/audit-logs/flagged-prices`
- **Required Role**: `admin`
- **Description**: Dedicated endpoint returning price alterations exceeding `PRICE_CHANGE_ALERT_PERCENT` (default 50) requiring administrative attention.
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "audit_log_id": 901,
        "product_id": 102,
        "product_title": "Raspberry Pi Pico W (Updated)",
        "supplier_company": "Acme Electronics Pvt Ltd",
        "old_price_paise": 55000,
        "new_price_paise": 85000,
        "percent_change": 54.55,
        "needs_review": true,
        "changed_at": "2026-11-06T19:32:00Z"
      }
    ]
  }
  ```

---

### 7.8 Acknowledge / Review Flagged Log
- **Method**: `PUT`
- **Path**: `/api/v1/admin/audit-logs/{id}/review`
- **Required Role**: `admin`
- **Request Body**:
  ```json
  {
    "needs_review": false,
    "review_note": "Verified legitimate price adjustment due to currency shift."
  }
  ```
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "message": "Audit log review updated."
  }
  ```

---

### 7.9 View Error Logs
- **Method**: `GET`
- **Path**: `/api/v1/admin/error-logs`
- **Required Role**: `admin`
- **Query Parameters**: `error_code`, `status_code`, `page`, `limit`
- **Response `200 OK`**:
  ```json
  {
    "success": true,
    "data": [
      {
        "id": 12,
        "request_id": "REQ-7b89f-20261106",
        "endpoint": "/api/v1/orders/checkout",
        "method": "POST",
        "status_code": 500,
        "error_code": "internal_server_error",
        "error_message": "Deadlock encountered when trying to get lock",
        "stack_trace": "Traceback (most recent call last):\n...",
        "user_id": 12,
        "created_at": "2026-11-06T19:25:00Z"
      }
    ]
  }
  ```
