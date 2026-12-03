# SPDX-License-Identifier: Apache-2.0
"""Scaled integer prices (spec §2): price = value x 10^-priceScale, exact on every platform."""
from decimal import Decimal, InvalidOperation


def to_scaled(price: str, scale: int) -> int:
    """Decimal string in international format without separators -> scaled integer.

    Refuses values with more fractional digits than the scale, so nothing is rounded silently.
    """
    if not isinstance(price, str) or "," in price:
        raise ValueError(f"price must be a decimal string without separators: {price!r}")
    try:
        d = Decimal(price)
    except InvalidOperation as e:
        raise ValueError(f"not a decimal price: {price!r}") from e
    scaled = d.scaleb(scale)
    if scaled != scaled.to_integral_value():
        raise ValueError(f"{price} has more than {scale} decimal places")
    return int(scaled)


def from_scaled(value: int, scale: int) -> Decimal:
    """Scaled integer -> exact Decimal with `scale` decimal places."""
    return Decimal(value).scaleb(-scale).quantize(Decimal(1).scaleb(-scale))
