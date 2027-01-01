"""Validation functions for Cart and Checkout payloads."""

from typing import Any, Dict

from app.middleware.error_handler import AppException
from app.utils.constants import ErrorCode


def validate_add_to_cart_payload(raw_data: Any) -> Dict[str, int]:
    """Validate payload for adding an item to the shopping cart.

    Expected format:
    {
        "product_id": int (> 0),
        "quantity": int (>= 1, optional, default: 1)
    }
    Any client-sent price is deliberately ignored and stripped.
    """
    if not isinstance(raw_data, dict):
        raise AppException(
            message="Request body must be a valid JSON object.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"body": "Expected a JSON object"},
        )

    product_id = raw_data.get("product_id")
    if product_id is None or not isinstance(product_id, int) or product_id <= 0:
        raise AppException(
            message="product_id must be a positive integer.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"product_id": "Must be an integer greater than 0"},
        )

    quantity = raw_data.get("quantity", 1)
    if not isinstance(quantity, int) or quantity < 1:
        raise AppException(
            message="Quantity must be an integer greater than 0.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"quantity": "Must be an integer greater than 0"},
        )

    return {
        "product_id": product_id,
        "quantity": quantity,
    }


def validate_update_cart_quantity_payload(raw_data: Any) -> int:
    """Validate payload for updating quantity of an item in the cart.

    Expected format:
    {
        "quantity": int (>= 1)
    }
    """
    if not isinstance(raw_data, dict):
        raise AppException(
            message="Request body must be a valid JSON object.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"body": "Expected a JSON object"},
        )

    quantity = raw_data.get("quantity")
    if quantity is None or not isinstance(quantity, int) or quantity < 1:
        raise AppException(
            message="Quantity must be an integer greater than 0.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"quantity": "Must be an integer greater than 0"},
        )

    return quantity


def validate_checkout_payload(raw_data: Any) -> Dict[str, Any]:
    """Validate payload for order checkout.

    Expected format:
    {
        "expected_total_paise": int (>= 0),
        "payment_method": str (optional, default: "card"),
        "mock_payment_status": str (optional, default: "success")
    }
    """
    if not isinstance(raw_data, dict):
        raise AppException(
            message="Request body must be a valid JSON object.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"body": "Expected a JSON object"},
        )

    expected_total_paise = raw_data.get("expected_total_paise")
    if (
        expected_total_paise is None
        or not isinstance(expected_total_paise, int)
        or expected_total_paise < 0
    ):
        raise AppException(
            message="expected_total_paise must be a non-negative integer.",
            code=ErrorCode.VALIDATION_ERROR.value,
            status_code=400,
            details={"expected_total_paise": "Must be a non-negative integer paise"},
        )

    payment_method = raw_data.get("payment_method", "card")
    if not isinstance(payment_method, str) or not payment_method.strip():
        payment_method = "card"

    mock_payment_status = raw_data.get("mock_payment_status", "success")
    if not isinstance(mock_payment_status, str):
        mock_payment_status = "success"

    return {
        "expected_total_paise": expected_total_paise,
        "payment_method": payment_method.strip().lower(),
        "mock_payment_status": mock_payment_status.strip().lower(),
    }
