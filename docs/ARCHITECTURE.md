# System Architecture & Technical Design

This document details the layered architecture, request lifecycle, authentication and role authorization mechanisms, payment service abstraction, concurrency management, and administrative CLI implementation for the multi-role electronics e-commerce marketplace.

---

## 1. Architectural Philosophy & Layered MVC Pattern

The backend follows a strict **Model-View-Controller (MVC) pattern augmented with a dedicated Service Layer**. Each file has exactly **one responsibility**.

```mermaid
flowchart TD
    Client["Client (React / Vite Frontend)"]
    
    subgraph MiddlewareLayer ["Middleware Layer"]
        ReqId["Request ID Generator"]
        AuthMid["JWT Auth Middleware"]
        RoleGuard["Role Guard Decorator (@require_roles)"]
        ErrMid["Global Error Handler"]
    end

    subgraph ControllerLayer ["Controller Layer (Thin Blueprints)"]
        Ctrl["Controller Function\n- Parse request payload\n- Basic HTTP validation\n- Call Service method\n- Delegate to View"]
    end

    subgraph ServiceLayer ["Service Layer (Pure Business Logic)"]
        Svc["Service Function\n- Transaction boundary\n- Concurrency locks (FOR UPDATE)\n- Pricing & Paise calculations\n- Audit & Price history triggers"]
        PaymentIntf["Payment Service Interface\n(MockPaymentService)"]
    end

    subgraph ModelLayer ["Model Layer (SQLAlchemy ORM)"]
        Models["Declarative Models\n- DB Tables\n- Foreign Keys & Constraints\n- Row persistence"]
    end

    subgraph ViewLayer ["View Layer (Serialization)"]
        Views["View Serializers\n- Standard Envelope formatting\n- DTO data masking\n- Meta/Pagination wrappers"]
    end

    Database[(MySQL 8 Database)]

    Client -->|"HTTP Request"| ReqId
    ReqId --> AuthMid
    AuthMid --> RoleGuard
    RoleGuard --> Ctrl
    Ctrl --> Svc
    Svc --> Models
    Svc --> PaymentIntf
    Models <--> Database
    Svc -->|"Domain Entity / DTO"| Ctrl
    Ctrl --> Views
    Views -->|"Formatted JSON Envelope"| Client
    
    ErrMid -.->|"Catches unhandled errors & logs to error_logs"| Database
    ErrMid -.->|"Standard Error JSON"| Client
```

### 1.1 Separation of Responsibilities

| Layer | Directory | Responsibility | What It Must NOT Do |
|---|---|---|---|
| **Controllers** | `backend/app/controllers/` | Route endpoints, parse query/body inputs, invoke services, invoke views for response formatting. | No SQL queries, no business rules, no price math, no direct DB commits. |
| **Services** | `backend/app/services/` | All business rules, transactions (`db.session`), inventory checks, paise calculations, audit log generation, payment calls. | No Flask `request`/`jsonify`, no HTTP status code references. |
| **Models** | `backend/app/models/` | SQLAlchemy declarative classes, table definitions, relationships, indexes, foreign keys. | No business logic, no external service calls, no HTTP references. |
| **Views** | `backend/app/views/` | Serialize domain model entities into standardized JSON response dictionaries. | No DB queries, no mutations, no business calculations. |
| **Middleware** | `backend/app/middleware/` | JWT token extraction, request context population (`flask.g.current_user`), role enforcement, global exception handling. | No route-specific business logic. |
| **CLI** | `backend/cli/` | Administrative tools (e.g. creating admins) outside HTTP request lifecycles. | No direct browser-facing endpoints. |

---

## 2. Request-Response Lifecycle Walkthrough

To trace how data moves through the layers, consider a customer checking out via `POST /api/v1/orders/checkout`:

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Client (Frontend)
    participant MW as Middleware (Auth & Role)
    participant Ctrl as CheckoutController
    participant Svc as CheckoutService
    participant Pricing as PricingService
    participant DB as MySQL 8 (InnoDB)
    participant Pay as MockPaymentService
    participant View as OrderView

    Customer->>MW: POST /api/v1/orders/checkout (Bearer JWT)
    MW->>MW: Decode JWT, verify signature, set g.current_user
    MW->>MW: @require_roles('customer') verifies role
    MW->>Ctrl: invoke checkout()
    
    Ctrl->>Ctrl: Parse JSON body: { expected_total_paise: 90000, payment_method: "card" }
    Ctrl->>Svc: process_checkout(customer_id, expected_total_paise, payment_method)
    
    rect rgb(245, 250, 255)
        Note over Svc, DB: Database Transaction Begin
        Svc->>DB: Fetch customer's cart items
        Svc->>DB: SELECT * FROM products WHERE id IN (...) FOR UPDATE
        Svc->>Pricing: compute_cart_total(cart_items, locked_products)
        Pricing-->>Svc: calculated_total_paise
        
        alt calculated_total_paise != expected_total_paise
            Note over Svc, DB: Rollback Transaction
            Svc-->>Ctrl: raise PriceMismatchException(expected, current)
            Ctrl-->>Customer: HTTP 409 Conflict (code: "price_changed")
        else Stock Insufficient
            Note over Svc, DB: Rollback Transaction
            Svc-->>Ctrl: raise InsufficientStockException(product_id)
            Ctrl-->>Customer: HTTP 422 Unprocessable Entity (code: "insufficient_stock")
        else Pricing and Stock Valid
            Svc->>DB: Deduct stock_quantity for locked products
            Svc->>DB: INSERT INTO orders & order_items (snapshot prices)
            Svc->>Pay: process_payment(order_id, calculated_total_paise, payment_method)
            Pay-->>Svc: PaymentResult(status="success", tx_ref="TX-MOCK-...")
            Svc->>DB: INSERT INTO payments & UPDATE orders status="paid"
            Svc->>DB: DELETE FROM cart_items WHERE cart_id = ...
            Note over Svc, DB: Commit Transaction
        end
    end
    
    Svc-->>Ctrl: OrderAggregateDTO
    Ctrl->>View: render_order_success(order_dto)
    View-->>Ctrl: serialized_json_dict
    Ctrl-->>Customer: HTTP 201 Created (Standard Envelope)
```

---

## 3. Authentication & Role Authorization Strategy

```mermaid
flowchart LR
    Request["Incoming HTTP Request"] --> BearerCheck{"Header has\nAuthorization: Bearer <token>?"}
    BearerCheck -- No --> Anonymous["g.current_user = None"]
    BearerCheck -- Yes --> TokenValid{"Verify JWT\nSignature & Exp"}
    TokenValid -- Expired / Invalid --> Ret401["Return HTTP 401\n(code: unauthorized)"]
    TokenValid -- Valid --> AttachContext["Extract claims: user_id, role\nLoad user into g.current_user"]
    
    Anonymous --> RouteGuard{"Endpoint requires\n@require_roles?"}
    AttachContext --> RouteGuard
    
    RouteGuard -- Public Endpoint --> ExecuteRoute["Controller Executes"]
    RouteGuard -- Role Required --> UserLoggedIn{"Is g.current_user\npresent?"}
    UserLoggedIn -- No --> Ret401
    UserLoggedIn -- Yes --> RoleMatches{"g.current_user.role\nin allowed_roles?"}
    RoleMatches -- No --> Ret403["Return HTTP 403\n(code: forbidden)"]
    RoleMatches -- Yes --> SupplierCheck{"Role is supplier?"}
    SupplierCheck -- No --> ExecuteRoute
    SupplierCheck -- Yes --> SupplierApproved{"supplier.status == 'approved'?"}
    SupplierApproved -- Yes --> ExecuteRoute
    SupplierApproved -- Pending --> RetSupplierPending["Return HTTP 403\n(code: supplier_pending)"]
    SupplierApproved -- Suspended --> RetSupplierSuspended["Return HTTP 403\n(code: supplier_suspended)"]
```

### 3.1 Password Security (bcrypt)
- Passwords are salted and hashed using `bcrypt` with a minimum cost factor of 12.
- Plaintext passwords never touch logs, storage, or serializers.

### 3.2 Token Architecture (JWT)
- **Access Tokens**: Short-lived (60 minutes). Contains `sub` (user ID), `role` (`customer` | `supplier` | `admin`), and `exp`.
- **Refresh Tokens**: Long-lived (7 days). Stored securely or issued with unique IDs (`jti`) to enable revocation on logout.
- Tokens are transmitted via the standard `Authorization: Bearer <token>` header.

### 3.3 Role Guard Decorator (`@require_roles`)
The `@require_roles(*roles)` decorator wraps controller actions:
```python
# Conceptual design of the decorator
def require_roles(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if not user:
                return error_response("unauthorized", "Authentication required", 401)
            if user.role not in allowed_roles:
                return error_response("forbidden", "Access denied for this role", 403)
            if user.role == "supplier":
                if user.supplier_profile.status != "approved":
                    return error_response("supplier_pending", "Supplier account not approved", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator
```

---

## 4. Payment Service Abstraction

Payment gateways frequently change across environments (e.g. mock in test/dev vs Razorpay/Stripe in production). The payment flow is strictly isolated behind an interface.

```mermaid
classDiagram
    class PaymentServiceInterface {
        <<interface>>
        +process_payment(order_id: int, amount_paise: int, payment_method: str, metadata: dict) PaymentResult
        +refund_payment(order_id: int, amount_paise: int, reason: str) RefundResult
    }

    class MockPaymentService {
        -simulate_latency: bool
        +process_payment(order_id: int, amount_paise: int, payment_method: str, metadata: dict) PaymentResult
        +refund_payment(order_id: int, amount_paise: int, reason: str) RefundResult
    }

    class PaymentResult {
        +status: str
        +transaction_reference: str
        +amount_paise: int
        +gateway_response: dict
        +is_success: bool
    }

    PaymentServiceInterface <|.. MockPaymentService : implements
    PaymentServiceInterface ..> PaymentResult : returns
```

### 4.1 Mock Implementation Behavior
- Accepts simulation flags in test payloads (e.g., `mock_payment_status: "failed"`).
- Automatically generates deterministic transaction references (e.g., `TX-MOCK-<timestamp>-<order_id>`).
- If payment fails, the transaction is rolled back cleanly and the order is not placed.

---

## 5. Price Mutation, Invalidation, & 50% Audit Alerts

### 5.1 Dynamic Cart Invalidation
Because carts store only `(cart_id, product_id, quantity)`, the cart requires no batch update jobs when a price changes.
1. Supplier updates price from ₹200 (20,000 paise) to ₹300 (30,000 paise).
2. Product record is updated in MySQL.
3. The next time the customer calls `GET /api/v1/cart`, the server dynamically joins with the `products` table and computes the total as $30,000 \times \text{qty}$.
4. If the customer submits checkout with `expected_total_paise = 20000`, the checkout transaction detects the mismatch and rejects the checkout with `price_changed`, forcing the customer to review the new price.

### 5.2 Price Change Audit & Alert Invariant
When a supplier modifies a product price:
1. `old_price` is retrieved.
2. `price_history` row is written: `(product_id, old_price, new_price, changed_by, NOW())`.
3. Percentage change is calculated:
   $$\text{percentage\_change} = \frac{|\text{new\_price} - \text{old\_price}|}{\text{old\_price}} \times 100$$
4. If $\text{percentage\_change} \ge \text{PRICE\_CHANGE\_ALERT\_PERCENT}$ (default: 50.0%):
   - An `audit_logs` entry is written with `needs_review = 1`.
   - The action is flagged for administrator review on the `/api/v1/admin/audit-logs/flagged-prices` dashboard.

---

## 6. Admin CLI Architecture & Execution

Public signup for `admin` accounts is strictly forbidden to prevent privilege escalation. Admins are provisioned solely through the command-line interface.

```mermaid
flowchart TD
    Shell["Terminal / CI / Host Environment"] -->|"flask admin create-admin"| ClickRunner["Click / Flask CLI Harness"]
    ClickRunner --> PromptInput{"Flags provided?\n--email, --password, --name"}
    PromptInput -- Missing --> StdinPrompt["Prompt interactively (mask password)"]
    PromptInput -- Provided --> Validate["Validate email & password strength"]
    StdinPrompt --> Validate
    Validate --> Service["Invoke AdminService.create_admin_user()"]
    Service --> Hash["Hash password with bcrypt (cost 12)"]
    Service --> InsertUser["INSERT INTO users (role='admin', is_active=1)"]
    Service --> LogAudit["INSERT INTO audit_logs (action='admin_created_via_cli')"]
    LogAudit --> Output["Print success message with user ID & email"]
```

### 6.1 CLI Command Usage
```bash
# Interactive mode (recommended for manual creation)
flask admin create-admin

# Direct parameter mode (for scripted deployments / Docker init)
flask admin create-admin --email admin@marketplace.com --password "SecureAdminPassword!2026" --name "System Administrator"
```

### 6.2 Security Invariants of the CLI Command
1. Cannot be executed over HTTP; requires direct host terminal or container access.
2. Validates that the email is not already taken.
3. Enforces strong password criteria (minimum 12 characters, uppercase, lowercase, numbers, special characters).
4. Commits an immutable audit log entry documenting that the admin account was created via the CLI.
