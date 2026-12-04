"""Price calculation. All amounts are whole cents (int), so no rounding errors
creep in; they are turned into decimal amounts only for responses.
"""

from dataclasses import dataclass
from typing import Any

# VAT_PERCENT is the VAT rate, in percent, added to the net price.
VAT_PERCENT = 25

# MAX_NET_CENTS is the largest net amount accepted. It keeps net × (100 + VAT_PERCENT)
# within a signed 64-bit integer, the same limit as the earlier Go version.
MAX_NET_CENTS = (2**63 - 1) // (100 + VAT_PERCENT)


class TotalTooLargeError(ValueError):
    """A price is larger than MAX_NET_CENTS."""

    def __init__(self) -> None:
        super().__init__("total price is too large")


@dataclass(frozen=True)
class TotalPrice:
    """A net amount and the VAT on it, in whole cents."""

    net_cents: int
    vat_cents: int

    @property
    def total_cents(self) -> int:
        """Net amount plus VAT."""
        return self.net_cents + self.vat_cents

    def to_json(self) -> dict[str, Any]:
        """Returns the price breakdown as it is sent in responses."""
        return {
            "priceExclVat": cents_to_amount(self.net_cents),
            "vat": cents_to_amount(self.vat_cents),
            "totalPrice": cents_to_amount(self.total_cents),
        }


def line_net_cents(price_cents: int, quantity: int) -> int:
    """Returns price_cents × quantity, excluding VAT.

    Raises TotalTooLargeError if the result would be larger than MAX_NET_CENTS.
    """
    if price_cents > 0 and quantity > MAX_NET_CENTS // price_cents:
        raise TotalTooLargeError()
    return price_cents * quantity


def add_vat(net_cents: int) -> TotalPrice:
    """Adds VAT to a net amount (at most MAX_NET_CENTS), rounded half up to whole cents."""
    vat_cents = (net_cents * VAT_PERCENT + 50) // 100
    return TotalPrice(net_cents=net_cents, vat_cents=vat_cents)


def cents_to_amount(cents: int) -> float:
    """Converts whole cents to a decimal amount for JSON responses."""
    return cents / 100
