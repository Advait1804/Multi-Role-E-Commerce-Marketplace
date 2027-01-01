# Project Conventions and Engineering Standards

This document establishes the architecture standards, folder layout, naming rules, API serialization envelopes, and quality tooling for the electronics e-commerce marketplace.

---

## 1. Directory Structure

The repository is structured into a separated backend and frontend layout. Every file must adhere strictly to the **Single Responsibility Principle (one responsibility per file)**.

```text
.
├── backend/
│   ├── app/
│   │   ├── __init__.py               # Flask app factory (create_app)
│   │   ├── config.py                 # Configuration settings (env-driven)
│   │   ├── extensions.py             # SQLAlchemy, Migrate, Bcrypt instances
│   │   ├── controllers/              # Thin Flask blueprints (HTTP routing & view binding only)
│   │   │   ├── __init__.py
│   │   │   ├── admin_controller.py
│   │   │   ├── auth_controller.py
│   │   │   ├── cart_controller.py
│   │   │   ├── checkout_controller.py
│   │   │   ├── product_controller.py
│   │   │   └── supplier_controller.py
│   │   ├── models/                   # SQLAlchemy ORM declarative models (no business logic)
│   │   │   ├── __init__.py
│   │   │   ├── audit_log_model.py
│   │   │   ├── cart_item_model.py
│   │   │   ├── cart_model.py
│   │   │   ├── category_model.py
│   │   │   ├── error_log_model.py
│   │   │   ├── order_item_model.py
│   │   │   ├── order_model.py
│   │   │   ├── payment_model.py
│   │   │   ├── price_history_model.py
│   │   │   ├── product_model.py
│   │   │   ├── supplier_profile_model.py
│   │   │   └── user_model.py
│   │   ├── services/                 # Pure domain & business logic, transaction scopes, locks
│   │   │   ├── __init__.py
│   │   │   ├── admin_service.py
│   │   │   ├── audit_service.py
│   │   │   ├── auth_service.py
│   │   │   ├── cart_service.py
│   │   │   ├── checkout_service.py
│   │   │   ├── payment_service.py    # Interface + MockPaymentService implementation
│   │   │   ├── pricing_service.py    # Server-side paise calculations & line totals
│   │   │   └── product_service.py
│   │   ├── views/                    # Presentation layer: response serialization schemas
│   │   │   ├── __init__.py
│   │   │   ├── admin_view.py
│   │   │   ├── auth_view.py
│   │   │   ├── cart_view.py
│   │   │   ├── error_view.py
│   │   │   ├── order_view.py
│   │   │   └── product_view.py
│   │   ├── middleware/               # Cross-cutting interceptors, auth, error handling
│   │   │   ├── __init__.py
│   │   │   ├── auth_middleware.py    # JWT extraction & context population
│   │   │   ├── error_handler.py      # Global exception translation to standard JSON
│   │   │   ├── logging_middleware.py # Request tracing & error_logs capture
│   │   │   └── role_guard.py         # Role verification decorator (@require_roles)
│   │   └── utils/                    # Shared pure functions, constants, formatting
│   │       ├── __init__.py
│   │       ├── constants.py          # Error codes, role definitions, config defaults
│   │       ├── currency.py           # Paise <-> INR conversion and formatting
│   │       └── validators.py         # Payload schema validation helpers
│   ├── cli/
│   │   ├── __init__.py
│   │   └── admin_cli.py              # CLI commands (e.g., create-admin)
│   ├── migrations/                   # Alembic schema versioning scripts
│   │   ├── env.py
│   │   └── versions/
│   ├── tests/                        # Automated test suites
│   │   ├── conftest.py               # Fixtures, test DB session, test client
│   │   ├── unit/                     # Unit tests for services, pricing, currency
│   │   ├── integration/              # Endpoint integration tests
│   │   └── concurrency/              # Pessimistic locking & checkout race tests
│   ├── pyproject.toml                # Ruff, mypy, pytest configuration
│   ├── requirements.txt              # Pinned backend dependencies
│   └── run.py                        # Local development entry point
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/               # Reusable presentational & UI components
│   │   │   ├── Navbar.jsx
│   │   │   ├── Footer.jsx
│   │   │   ├── ProductCard.jsx
│   │   │   ├── ProtectedRoute.jsx
│   │   │   └── AlertBanner.jsx
│   │   ├── context/                  # React global state providers
│   │   │   ├── AuthContext.jsx       # User auth state, token management
│   │   │   └── CartContext.jsx       # Client-side cart snapshot & sync
│   │   ├── hooks/                    # Custom React hooks
│   │   │   ├── useAuth.js
│   │   │   ├── useCart.js
│   │   │   └── useFetch.js
│   │   ├── pages/                    # Routed application views
│   │   │   ├── CustomerHomePage.jsx
│   │   │   ├── ProductDetailPage.jsx
│   │   │   ├── CartPage.jsx
│   │   │   ├── CheckoutPage.jsx
│   │   │   ├── LoginPage.jsx
│   │   │   ├── RegisterPage.jsx
│   │   │   ├── SupplierDashboardPage.jsx
│   │   │   ├── SupplierProductsPage.jsx
│   │   │   ├── AdminDashboardPage.jsx
│   │   │   ├── AdminSuppliersPage.jsx
│   │   │   └── AdminAuditLogsPage.jsx
│   │   ├── services/                 # Axios / HTTP API communication layer
│   │   │   ├── api.js                # Axios instance with interceptors
│   │   │   ├── authService.js
│   │   │   ├── productService.js
│   │   │   ├── cartService.js
│   │   │   ├── orderService.js
│   │   │   └── adminService.js
│   │   ├── App.jsx                   # Route declarations
│   │   ├── index.css                 # Global CSS variables, resets, responsive layout
│   │   └── main.jsx                  # React DOM root mounting
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── .eslintrc.cjs
│
├── docs/                             # Architecture, schema, contracts, and briefs
│   ├── PROJECT_BRIEF.md
│   ├── DATA_MODEL.md
│   ├── API_CONTRACT.md
│   └── ARCHITECTURE.md
└── CONVENTIONS.md
```

---

## 2. Naming Conventions

### 2.1 Backend (Python 3.12)
- **Files & Modules**: `snake_case.py` (e.g., `checkout_service.py`, `user_model.py`).
- **Classes**: `PascalCase` (e.g., `ProductModel`, `CheckoutService`, `AuthView`).
- **Functions & Methods**: `snake_case` (e.g., `calculate_line_total`, `execute_checkout`).
- **Variables**: `snake_case` (e.g., `unit_price_paise`, `supplier_id`).
- **Constants**: `SCREAMING_SNAKE_CASE` (e.g., `PRICE_CHANGE_ALERT_PERCENT`, `DEFAULT_PAGE_SIZE`).
- **Database Tables**: Plural `snake_case` (e.g., `users`, `products`, `order_items`).
- **Database Columns**: Singular `snake_case` (e.g., `id`, `unit_price_paise`, `created_at`).
- **Foreign Keys**: `<singular_table_name>_id` (e.g., `product_id`, `supplier_id`, `order_id`).

### 2.2 Frontend (React & JavaScript)
- **Component & Page Files**: `PascalCase.jsx` (e.g., `ProductCard.jsx`, `CheckoutPage.jsx`).
- **Hook Files**: `useCamelCase.js` (e.g., `useAuth.js`, `useCart.js`).
- **Service & Utility Files**: `camelCase.js` (e.g., `api.js`, `productService.js`).
- **Component Functions**: `PascalCase` (e.g., `function ProductCard({ product }) { ... }`).
- **Functions, Methods, Variables**: `camelCase` (e.g., `fetchCartItems`, `totalPricePaise`).
- **Constants**: `SCREAMING_SNAKE_CASE` (e.g., `API_BASE_URL`, `TOKEN_STORAGE_KEY`).
- **CSS Classes**: `kebab-case` (e.g., `product-card-container`, `btn-primary`).

---

## 3. Standard API Serialization Envelope

Every JSON response from the REST API must conform to the unified envelope structure.

### 3.1 Success Response Envelope
Status Code: `200 OK` or `201 Created`
```json
{
  "success": true,
  "data": {
    "item": {}
  },
  "message": "Resource created successfully",
  "meta": {
    "page": 1,
    "limit": 20,
    "total": 42
  }
}
```
*Note: `meta` is optional and utilized for paginated or batch operations.*

### 3.2 Error Response Envelope
Status Code: `4xx` or `5xx`
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE_STRING",
    "message": "A clear, actionable description of what went wrong.",
    "details": {
      "field_name": "Specific reason for field rejection"
    }
  }
}
```

### 3.3 Standard Error Codes Catalog

| HTTP Status | Error Code (`code`) | Meaning / Trigger Condition |
|---|---|---|
| `400` | `bad_request` | Malformed JSON or invalid query syntax. |
| `400` | `validation_error` | Request body failed field-level schema validation. |
| `401` | `unauthorized` | Missing, expired, or invalid JWT token. |
| `403` | `forbidden` | Authenticated user lacks permission (role mismatch or resource non-ownership). |
| `403` | `supplier_pending` | Supplier account is awaiting admin approval and cannot publish items. |
| `403` | `supplier_suspended` | Supplier account has been suspended by an administrator. |
| `404` | `not_found` | Requested resource does not exist or has been soft-deleted. |
| `409` | `conflict` | Generic state conflict (e.g., duplicate email registration). |
| `409` | `price_changed` | **Checkout guard triggered**: One or more item prices changed since client viewed them. |
| `422` | `insufficient_stock` | Requested quantity exceeds available inventory during checkout. |
| `500` | `internal_server_error` | Unhandled exception caught by global middleware and logged to `error_logs`. |

---

## 4. Financial Calculations & Monetary Precision Standards

1. **Storage Unit**: All financial figures (`unit_price`, `line_total`, `total_amount`, `refund_amount`) must be represented and stored as **integer paise** (e.g., `BIGINT UNSIGNED`).
2. **Formula**:
   $$\text{line\_total\_paise} = \text{unit\_price\_paise} \times \text{quantity}$$
   Example: 1 unit at ₹200.00 = 20,000 paise. 5 units = $20,000 \times 5 = 100,000\text{ paise}$ (₹1,000.00).
3. **No Floats**: Floating point arithmetic (`float` / `double`) is strictly forbidden for money in backend logic and database columns.
4. **Presentation Only**: Conversion from paise to Rupee strings (e.g., `₹200.00`) occurs strictly in the frontend display components or dedicated view formatters.

---

## 5. Tooling, Linting, & Code Quality

### 5.1 Backend Tools (Python 3.12)
- **Linter & Formatter**: `ruff`
  - Line length: 100 characters.
  - Python target: `py312`.
  - Enforces PEP 8, imports sorting, flake8 rules, and code complexity.
- **Type Checking**: `mypy` (strict mode on service and model layers).
- **Test Runner**: `pytest`
  - Unit tests: fast in-memory checks.
  - Concurrency tests: transaction isolation and `SELECT FOR UPDATE` verification.

### 5.2 Frontend Tools (React & Vite)
- **Linter**: `eslint` with `@eslint/js`, `eslint-plugin-react`, `eslint-plugin-react-hooks`.
- **Formatter**: `prettier`
  - Print width: 100.
  - Single quotes: true.
  - Trailing commas: `es5`.
  - Tab width: 2 spaces.

---

## 6. Approved Dependencies

To uphold predictability and security, only dependencies listed below are approved for initial implementation. **Any additional dependency requires explicit user approval prior to installation.**

### Backend Dependencies
- `flask`: Microframework for REST API routing.
- `sqlalchemy`: Object-relational mapping and connection pooling.
- `alembic`: Database schema migrations.
- `pymysql` & `cryptography`: MySQL 8 driver and crypto engine.
- `pyjwt`: JSON Web Token generation and validation.
- `bcrypt`: Cryptographic password hashing.
- `marshmallow` or `pydantic`: Serialization and input validation.
- `python-dotenv`: Environment configuration management.
- `click`: CLI tooling for admin commands.
- `pytest` & `pytest-mock`: Test framework.
- `ruff`: Python formatting and linting.
- `mypy`: Static type checker.

### Frontend Dependencies
- `react` & `react-dom`: UI rendering engine.
- `vite`: Build tool and development server.
- `react-router-dom`: Client-side routing.
- `axios`: HTTP client with interceptors.
- `lucide-react`: Lightweight icon library.
- `eslint` & `prettier`: Code quality and styling.

---

## 7. Version Control & Operational Safety Rules

1. **Secrets**: Never commit `.env` files, API keys, passwords, or production credentials. Store example variables in `.env.example`.
2. **Commit Format**: Conventional Commits:
   - `feat(scope): ...`
   - `fix(scope): ...`
   - `docs(scope): ...`
   - `test(scope): ...`
   - `refactor(scope): ...`
3. **Destructive Commands**: Running drop-database, hard-resets, or unversioned migration commands is prohibited without prior user confirmation.
