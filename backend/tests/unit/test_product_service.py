"""Unit tests for product validation, pricing calculations, and threshold alerting."""

import pytest

from app.utils.product_validators import (
    validate_create_product_payload,
    validate_price_update_payload,
    validate_update_product_payload,
)
from app.utils.validators import ValidationError


def test_validate_create_product_success():
    """Verify valid product creation payload passes validation."""
    payload = {
        "title": "ESP32-S3 NodeMCU",
        "description": "Dual core MCU with WiFi & BLE",
        "category_id": 1,
        "unit_price_paise": 65000,
        "stock_quantity": 25,
        "is_active": True,
    }
    validated = validate_create_product_payload(payload)
    assert validated["title"] == "ESP32-S3 NodeMCU"
    assert validated["unit_price_paise"] == 65000
    assert validated["stock_quantity"] == 25
    assert validated["category_id"] == 1


def test_validate_create_product_price_failures():
    """Verify that unit_price_paise must strictly be a positive integer (> 0)."""
    # Price is zero
    with pytest.raises(ValidationError) as exc_0:
        validate_create_product_payload({"title": "Test", "category_id": 1, "unit_price_paise": 0})
    assert "positive integer greater than zero" in str(exc_0.value.message)

    # Price is negative
    with pytest.raises(ValidationError) as exc_neg:
        validate_create_product_payload(
            {"title": "Test", "category_id": 1, "unit_price_paise": -500}
        )
    assert "positive integer greater than zero" in str(exc_neg.value.message)

    # Price is float
    with pytest.raises(ValidationError) as exc_float:
        validate_create_product_payload(
            {"title": "Test", "category_id": 1, "unit_price_paise": 199.99}
        )
    assert "positive integer greater than zero" in str(exc_float.value.message)


def test_validate_create_product_stock_failures():
    """Verify that stock_quantity must strictly be a non-negative integer (>= 0)."""
    # Stock is negative
    with pytest.raises(ValidationError) as exc_neg:
        validate_create_product_payload(
            {
                "title": "Test",
                "category_id": 1,
                "unit_price_paise": 1000,
                "stock_quantity": -1,
            }
        )
    assert "non-negative integer" in str(exc_neg.value.message)

    # Stock is float
    with pytest.raises(ValidationError) as exc_float:
        validate_create_product_payload(
            {
                "title": "Test",
                "category_id": 1,
                "unit_price_paise": 1000,
                "stock_quantity": 4.5,
            }
        )
    assert "non-negative integer" in str(exc_float.value.message)


def test_validate_price_update():
    """Verify price mutation validator enforces positive integers."""
    assert validate_price_update_payload({"new_unit_price_paise": 25000}) == 25000

    with pytest.raises(ValidationError):
        validate_price_update_payload({"new_unit_price_paise": 0})

    with pytest.raises(ValidationError):
        validate_price_update_payload({"new_unit_price_paise": -100})

    with pytest.raises(ValidationError):
        validate_price_update_payload({"new_unit_price_paise": 55.5})


def test_validate_update_metadata():
    """Verify partial metadata update validation."""
    validated = validate_update_product_payload(
        {
            "title": "Updated Title",
            "stock_quantity": 50,
            "is_active": False,
        }
    )
    assert validated["title"] == "Updated Title"
    assert validated["stock_quantity"] == 50
    assert validated["is_active"] is False

    with pytest.raises(ValidationError):
        validate_update_product_payload({"stock_quantity": -10})
