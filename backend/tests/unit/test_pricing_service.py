"""Unit tests for PricingService and MockPaymentService."""

import pytest

from app.models.product_model import ProductModel
from app.services.payment_service import MockPaymentService
from app.services.pricing_service import PricingService
from app.utils.constants import PaymentStatus


def test_line_total_calculation():
    """Verify line_total = unit_price x quantity in integer paise."""
    # Acceptance criteria: 1 unit at Rs 200 (20,000 paise) becomes Rs 1000 (100,000 paise) at 5 units
    unit_price_paise = 20000
    quantity = 5
    line_total = PricingService.calculate_line_total(unit_price_paise, quantity)
    assert line_total == 100000

    # 1 unit
    assert PricingService.calculate_line_total(20000, 1) == 20000
    # 0 quantity
    assert PricingService.calculate_line_total(20000, 0) == 0


def test_pricing_service_rejects_negative_or_invalid_inputs():
    """Verify that PricingService rejects negative values or float precision."""
    with pytest.raises(ValueError):
        PricingService.calculate_line_total(-100, 2)

    with pytest.raises(ValueError):
        PricingService.calculate_line_total(100, -2)

    with pytest.raises(ValueError):
        # Floats are strictly prohibited for monetary integers
        PricingService.calculate_line_total(100.5, 2)  # type: ignore


def test_calculate_cart_totals_aggregates_multiple_items():
    """Verify cart totals aggregation across multiple product items."""
    # Mock product instances without DB attachment
    p1 = ProductModel(
        id=1,
        title="ESP32 Dev Board",
        unit_price_paise=45000,
        stock_quantity=10,
        is_active=True,
        is_deleted=False,
    )
    p2 = ProductModel(
        id=2,
        title="USB-C Cable",
        unit_price_paise=15000,
        stock_quantity=5,
        is_active=True,
        is_deleted=False,
    )
    p3 = ProductModel(
        id=3,
        title="OOS Sensor",
        unit_price_paise=30000,
        stock_quantity=0,
        is_active=True,
        is_deleted=False,
    )

    items = [(p1, 2), (p2, 3), (p3, 1)]
    result = PricingService.calculate_cart_totals(items)

    # p1: 45000 * 2 = 90000
    # p2: 15000 * 3 = 45000
    # p3: 30000 * 1 = 30000
    # Total: 165000 paise
    assert result["total_amount_paise"] == 165000
    assert result["total_item_count"] == 6
    assert len(result["items"]) == 3

    # Check line item details
    item1 = result["items"][0]
    assert item1["product_id"] == 1
    assert item1["unit_price_paise"] == 45000
    assert item1["line_total_paise"] == 90000
    assert item1["is_available"] is True

    # Check out-of-stock item availability flag
    item3 = result["items"][2]
    assert item3["product_id"] == 3
    assert item3["is_available"] is False


def test_mock_payment_service():
    """Verify MockPaymentService deterministic success and failure handling."""
    gateway = MockPaymentService()

    # Success scenario
    success_res = gateway.process_payment(
        order_id=10,
        amount_paise=50000,
        payment_method="card",
        mock_status="success",
    )
    assert success_res.success is True
    assert success_res.status == PaymentStatus.SUCCESS.value
    assert success_res.amount_paise == 50000
    assert success_res.transaction_reference.startswith("TX-MOCK-")
    assert success_res.error_message is None

    # Failure scenario
    failed_res = gateway.process_payment(
        order_id=11,
        amount_paise=50000,
        payment_method="card",
        mock_status="failed",
    )
    assert failed_res.success is False
    assert failed_res.status == PaymentStatus.FAILED.value
    assert failed_res.error_message is not None
