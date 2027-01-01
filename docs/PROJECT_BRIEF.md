# Project Brief: Production-Ready Multi-Role Electronics E-Commerce Marketplace

## PROJECT
- **Roles**: customer, supplier, admin.
- **Stack**: Python 3.12 + Flask REST API, MySQL 8, React (Vite) + HTML/CSS. New empty repo.
- **Backend Architecture**: MVC
  - `models/` (SQLAlchemy)
  - `controllers/` (thin Flask blueprints, no business logic)
  - `services/` (all business logic)
  - `views/` (response schemas)
  - React is the view layer of the frontend.
  - One responsibility per file.

---

## BUSINESS RULES
1. **Supplier Listings & Product Control**: Suppliers list electronic goods and set their own unit price and stock. They can edit the price later and can add or soft-delete only their own items.
2. **Pricing Calculation & Currency Units**: `line_total = unit_price x quantity` (example: 1 unit at Rs 200 becomes Rs 1000 at 5 units). Money is stored as integer paise. Pricing is computed server-side only; never trust client-sent prices.
3. **Cart Invalidation vs Order Immutability**: A price edit applies immediately to all carts and future purchases. Placed orders never change: `order_items` store a price snapshot.
4. **Checkout Concurrency & Price Guard**: Checkout re-prices every item inside a DB transaction with row locks. If the total differs from what the client last saw, stop with a `"price_changed"` error.
5. **Price Audit Trail & Flagging**: Every price edit writes a `price_history` row. A change larger than `PRICE_CHANGE_ALERT_PERCENT` (config, default 50) also creates an audit log entry flagged `"needs review"`.
6. **Payment Abstraction**: Payments are mocked behind a service interface.
7. **Account Creation & Supplier Approval Lifecycle**: Admin accounts are created only by a CLI command, never by public signup. Suppliers start "pending" until an admin approves them.
8. **Admin Observability**: Admin monitors users, suppliers, products, orders, audit logs, error logs, and flagged price changes.

---

## PROCESS RULES
- Work in Planning mode: produce an implementation plan first and wait for my approval.
- Verify work with tests. For UI work, run the app in the browser and attach screenshots.
- Ask before adding dependencies not listed in `CONVENTIONS.md` or running destructive commands. Never commit secrets.
