# Multi-Role Electronics E-Commerce Marketplace (`In Progress`)

A full-stack electronics e-commerce platform built with a **Flask (Python) MVC REST API**, **SQLAlchemy** (**MySQL** / **SQLite**), and **React (Vite)** supporting role-specific portals for **Customers**, **Suppliers**, and **Administrators**.

---

## Project Status Breakdown

### Implemented (Completed)
- [x] **Flask MVC Backend (`backend/app/`):** Structured into `models/`, `controllers/`, `services/`, and `views/` using SQLAlchemy ORM.
- [x] **Authentication & RBAC:** User registration/login, `bcrypt` password hashing, `PyJWT` access & refresh tokens, `@role_required` route protection, supplier approval workflow (`pending` → `approved`), and CLI-based admin creation.
- [x] **Dedicated React Portals (`frontend/src/`):**
  - **Customer Storefront:** Catalog search, category filtering, product detail view, shopping cart with live price recalculation, checkout, and order history.
  - **Supplier Studio (`/supplier`):** Manage own inventory only — add/edit products (name, photo upload/URL, price, description, category, stock), update prices with `price_history` tracking, and soft-delete listings.
  - **Admin Control Center (`/admin`):** Platform overview KPIs, supplier approvals, user management, product category/info moderation & deletion, and order monitoring.
- [x] **Server-Side Integer-Paise Pricing & Order Snapshots:** Monetary values computed server-side in integer paise (`BIGINT`); live carts dynamically re-price while placed orders store immutable price snapshots in `order_items`.

### Future Scope (To Be Implemented)
- [ ] **API Rate Limiting:** Sliding-window request throttling on `/auth/login` and `/auth/register` to mitigate brute-force attempts (`429 rate_limit_exceeded`).
- [ ] **Centralized `error_logs` Monitoring:** Global unhandled exception and failed-checkout logging table with admin log filtering and request ID tracking.
- [ ] **Automated `pytest` Suite:** Unit, integration, and concurrency test suite covering RBAC enforcement, integer-paise pricing invariants, and simultaneous checkout race-condition checks.

---

## Tech Stack
- **Backend:** Python, Flask, SQLAlchemy, PyJWT, bcrypt
- **Database:** MySQL / SQLite
- **Frontend:** React (Vite), React Router, Axios
- **Planned Testing & Tooling:** Pytest

---

## Repository Layout
```text
.
├── backend/
│   ├── app/
│   │   ├── controllers/     # Flask blueprints (HTTP routing)
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── services/        # Business logic & pricing calculations
│   │   ├── views/           # JSON serialization schemas
│   │   └── middleware/      # JWT auth & role guards
│   ├── seed_dev_data.py     # Development data seeder
│   └── run.py               # Local Flask entry point
├── frontend/
│   └── src/
│       ├── components/      # Navbar, ProductCard, ProtectedRoute, Modals
│       ├── context/         # AuthContext & CartContext
│       ├── pages/           # Customer, Supplier & Admin portals
│       └── services/        # Axios API clients
└── docs/                    # Architecture, data model & API contract specs
```

---

## Local Setup

### 1. Backend
```bash
cd backend
pip install -r requirements.txt
python seed_dev_data.py
python run.py
```
Runs the Flask API on `http://127.0.0.1:5000`.

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.
