"""Application constants, role enumerations, and standard error codes."""

from enum import Enum


class UserRole(str, Enum):
    CUSTOMER = "customer"
    SUPPLIER = "supplier"
    ADMIN = "admin"


class SupplierStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"


class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"
    FULFILLED = "fulfilled"


class PaymentStatus(str, Enum):
    INITIATED = "initiated"
    SUCCESS = "success"
    FAILED = "failed"
    REFUNDED = "refunded"


class ErrorCode(str, Enum):
    BAD_REQUEST = "bad_request"
    VALIDATION_ERROR = "validation_error"
    UNAUTHORIZED = "unauthorized"
    FORBIDDEN = "forbidden"
    SUPPLIER_PENDING = "supplier_pending"
    SUPPLIER_SUSPENDED = "supplier_suspended"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    PRICE_CHANGED = "price_changed"
    INSUFFICIENT_STOCK = "insufficient_stock"
    INTERNAL_SERVER_ERROR = "internal_server_error"
    PAYMENT_FAILED = "payment_failed"
