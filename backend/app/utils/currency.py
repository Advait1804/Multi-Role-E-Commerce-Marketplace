"""Currency and monetary utilities.

All prices and line totals are stored strictly as integer paise.
Zero floating-point arithmetic is permitted for monetary calculations.
"""


def calculate_line_total_paise(unit_price_paise: int, quantity: int) -> int:
    """Calculate line total in paise.

    Formula: line_total = unit_price * quantity
    Example: 1 unit @ Rs 200 (20000 paise) * 5 units = 100000 paise (Rs 1000).
    """
    if unit_price_paise < 0:
        raise ValueError("unit_price_paise cannot be negative")
    if quantity < 0:
        raise ValueError("quantity cannot be negative")
    return int(unit_price_paise * quantity)


def paise_to_rupees_str(paise: int) -> str:
    """Format paise to human-readable Indian Rupee string (presentation only)."""
    rupees = paise / 100.0
    return f"₹{rupees:,.2f}"


def rupees_to_paise(rupees: float) -> int:
    """Convert Rupee value to integer paise."""
    return int(round(rupees * 100))
