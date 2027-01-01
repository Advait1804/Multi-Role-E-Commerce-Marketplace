"""Input validation routines for product catalog and supplier operations."""

from typing import Any, Dict

from app.utils.validators import ValidationError


def validate_create_product_payload(data: Any) -> Dict[str, Any]:
    """Validate product creation payload submitted by an approved supplier."""
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")

    details: Dict[str, str] = {}

    # Title validation
    title = data.get("title")
    if not title or not isinstance(title, str) or len(title.strip()) < 2:
        details["title"] = "Title is required and must be at least 2 characters long."
    elif len(title.strip()) > 255:
        details["title"] = "Title must not exceed 255 characters."

    # Category validation
    category_id = data.get("category_id")
    if (
        category_id is None
        or isinstance(category_id, bool)
        or not isinstance(category_id, int)
        or category_id <= 0
    ):
        details["category_id"] = "A valid positive integer category_id is required."

    # Unit price validation (paise, strictly positive)
    price = data.get("unit_price_paise")
    if price is None or isinstance(price, bool) or not isinstance(price, int) or price <= 0:
        details["unit_price_paise"] = (
            "Unit price in paise must be a positive integer greater than zero."
        )

    # Stock quantity validation (non-negative integer)
    stock = data.get("stock_quantity", 0)
    if stock is None or isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
        details["stock_quantity"] = (
            "Stock quantity must be a non-negative integer (zero or greater)."
        )

    # Active flag validation
    is_active = data.get("is_active", True)
    if not isinstance(is_active, bool):
        details["is_active"] = "is_active must be a boolean."

    description = data.get("description")
    if description is not None and not isinstance(description, str):
        details["description"] = "Description must be a string."

    image_url = data.get("image_url")
    if image_url is not None and not isinstance(image_url, str):
        details["image_url"] = "image_url must be a valid string URL or path."
    elif isinstance(image_url, str) and image_url.strip():
        cleaned_url = image_url.strip()
        if not (
            cleaned_url.startswith("http://")
            or cleaned_url.startswith("https://")
            or cleaned_url.startswith("/api/")
            or cleaned_url.startswith("data:image/")
        ):
            details["image_url"] = (
                "image_url must start with http://, https://, /api/, or data:image/."
            )

    if details:
        first_error = next(iter(details.values()))
        raise ValidationError(message=first_error, details=details)

    return {
        "title": title.strip(),
        "description": description.strip() if description else None,
        "image_url": image_url.strip() if isinstance(image_url, str) and image_url.strip() else None,
        "category_id": category_id,
        "unit_price_paise": price,
        "stock_quantity": stock,
        "is_active": is_active,
    }


def validate_update_product_payload(data: Any) -> Dict[str, Any]:
    """Validate product metadata update payload (excluding price)."""
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")

    details: Dict[str, str] = {}
    sanitized: Dict[str, Any] = {}

    if "title" in data:
        title = data["title"]
        if not title or not isinstance(title, str) or len(title.strip()) < 2:
            details["title"] = "Title must be at least 2 characters long."
        elif len(title.strip()) > 255:
            details["title"] = "Title must not exceed 255 characters."
        else:
            sanitized["title"] = title.strip()

    if "description" in data:
        desc = data["description"]
        if desc is not None and not isinstance(desc, str):
            details["description"] = "Description must be a string."
        else:
            sanitized["description"] = desc.strip() if desc else None

    if "image_url" in data:
        img = data["image_url"]
        if img is not None and not isinstance(img, str):
            details["image_url"] = "image_url must be a valid string URL or path."
        elif isinstance(img, str) and img.strip():
            cleaned_url = img.strip()
            if not (
                cleaned_url.startswith("http://")
                or cleaned_url.startswith("https://")
                or cleaned_url.startswith("/api/")
                or cleaned_url.startswith("data:image/")
            ):
                details["image_url"] = (
                    "image_url must start with http://, https://, /api/, or data:image/."
                )
            else:
                sanitized["image_url"] = cleaned_url
        else:
            sanitized["image_url"] = None

    if "stock_quantity" in data:
        stock = data["stock_quantity"]
        if stock is None or isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
            details["stock_quantity"] = "Stock quantity must be a non-negative integer."
        else:
            sanitized["stock_quantity"] = stock

    if "category_id" in data:
        cat_id = data["category_id"]
        if cat_id is None or isinstance(cat_id, bool) or not isinstance(cat_id, int) or cat_id <= 0:
            details["category_id"] = "category_id must be a positive integer."
        else:
            sanitized["category_id"] = cat_id

    if "is_active" in data:
        active = data["is_active"]
        if not isinstance(active, bool):
            details["is_active"] = "is_active must be a boolean."
        else:
            sanitized["is_active"] = active

    if details:
        first_error = next(iter(details.values()))
        raise ValidationError(message=first_error, details=details)

    return sanitized


def validate_price_update_payload(data: Any) -> int:
    """Validate price mutation payload. Returns positive integer new_unit_price_paise."""
    if not isinstance(data, dict):
        raise ValidationError("Request body must be a valid JSON object.")

    price = data.get("new_unit_price_paise")
    if price is None or isinstance(price, bool) or not isinstance(price, int) or price <= 0:
        raise ValidationError(
            message="new_unit_price_paise must be a positive integer greater than zero.",
            details={"new_unit_price_paise": "Must be an integer > 0."},
        )

    return price
