"""
INR (Indian Rupee, ₹) Formatting Utilities.
Implements the Indian numbering system grouping (e.g., ₹1,35,000.00).
"""

from __future__ import annotations
from typing import Union


def format_inr(amount: Union[float, int], include_symbol: bool = True) -> str:
    """
    Format numeric amount into Indian Rupee representation (e.g., ₹1,35,000.00).
    Follows the Indian numbering system: the last 3 digits before decimal are grouped,
    followed by groupings of 2 digits for thousands, lakhs, and crores.

    Examples:
        format_inr(0) -> "₹0.00"
        format_inr(999) -> "₹999.00"
        format_inr(1299.5) -> "₹1,299.50"
        format_inr(99999) -> "₹99,999.00"
        format_inr(135000) -> "₹1,35,000.00"
        format_inr(10000000) -> "₹1,00,00,000.00"
        format_inr(-500) -> "-₹500.00"
    """
    is_negative = amount < 0
    abs_amount = abs(amount)

    # Format to 2 decimal places
    formatted_float = f"{abs_amount:.2f}"
    int_part, dec_part = formatted_float.split(".")

    if len(int_part) <= 3:
        grouped_int = int_part
    else:
        last_three = int_part[-3:]
        remaining = int_part[:-3]

        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)

        grouped_int = ",".join(groups) + "," + last_three

    formatted_str = f"{grouped_int}.{dec_part}"

    if include_symbol:
        return f"-₹{formatted_str}" if is_negative else f"₹{formatted_str}"
    return f"-{formatted_str}" if is_negative else formatted_str
