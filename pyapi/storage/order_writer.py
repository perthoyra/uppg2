"""OrderWriter: writes validated and priced orders as text files to a folder."""

import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# MAX_ORDERS_PER_DAY is how many order files one customer can get on one date
# (firstname_lastname_yyyyMMdd.txt, then _2 up to this number).
MAX_ORDERS_PER_DAY = 1000


class StorageError(Exception):
    """An order that cannot be saved, for reasons other than the file system."""


@dataclass(frozen=True)
class OrderLine:
    """One product of an Order. Amounts are in whole cents, excluding VAT."""

    product_id: str
    name: str
    quantity: int
    unit_price_cents: int
    line_total_cents: int  # unit_price_cents × quantity


@dataclass(frozen=True)
class Order:
    """A validated and priced order, as it is written to file. Amounts are in whole cents."""

    first_name: str
    last_name: str
    street_address: str
    postal_code: str
    city: str
    lines: tuple[OrderLine, ...]
    price_excl_vat_cents: int
    vat_percent: int
    vat_cents: int
    total_price_cents: int
    date: datetime


class OrderWriter:
    """Writes orders as text files to a folder. The folder is created when
    the first order is written.
    """

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def write(self, order: Order) -> str:
        """Saves the order as firstname_lastname_yyyyMMdd.txt (from order.date)
        and returns the file name.

        If that file exists, a counter is added (_2, _3, ...); an existing file
        is never overwritten. Raises StorageError if the names give no file name
        or the customer has MAX_ORDERS_PER_DAY orders that day, and OSError if
        the file system fails.
        """
        first_name = file_name_part(order.first_name)
        last_name = file_name_part(order.last_name)
        if not first_name or not last_name:
            raise StorageError("first and last name must contain at least one letter or digit")
        self._directory.mkdir(parents=True, exist_ok=True)

        base_name = f"{first_name}_{last_name}_{order.date:%Y%m%d}"
        content = format_order(order)
        for number in range(1, MAX_ORDERS_PER_DAY + 1):
            file_name = f"{base_name}.txt" if number == 1 else f"{base_name}_{number}.txt"
            try:
                # Mode "x" fails if the file exists, so two orders never overwrite each other.
                with open(self._directory / file_name, "x", encoding="utf-8", newline="\n") as file:
                    file.write(content)
            except FileExistsError:
                continue
            return file_name
        raise StorageError(f"more than {MAX_ORDERS_PER_DAY} orders for {base_name}")


def format_order(order: Order) -> str:
    """Returns the text written to the order file."""
    text = [
        f"Beställningsdatum: {order.date:%Y-%m-%d %H:%M:%S}",
        "",
        f"Kundnamn:          {order.first_name} {order.last_name}",
        f"Gatuadress:        {order.street_address}",
        f"Postnummer:        {order.postal_code}",
        f"Postort:           {order.city}",
        "",
        "Produkter:",
    ]
    for line in order.lines:
        text.append(
            f"  {line.name} (id {line.product_id}): {line.quantity} x "
            f"{format_amount(line.unit_price_cents)} = {format_amount(line.line_total_cents)}"
        )
    text += [
        "",
        f"Pris ex. moms: {format_amount(order.price_excl_vat_cents)}",
        f"Moms ({order.vat_percent}%):    {format_amount(order.vat_cents)}",
        f"Totalt:        {format_amount(order.total_price_cents)}",
    ]
    return "\n".join(text) + "\n"


def format_amount(cents: int) -> str:
    """Formats whole cents as an amount with two decimals, e.g. 1573 -> "15.73"."""
    return f"{cents // 100}.{cents % 100:02d}"


def file_name_part(name: str) -> str:
    """Turns a name into a safe part of a file name: lower case, letters and
    digits kept, spaces and hyphens become "-", everything else (such as "/",
    "\\" or ".") is dropped. "Anna Maria" becomes "anna-maria".

    An empty result means the name cannot be used in a file name.
    """
    kept = []
    for char in name.lower():
        category = unicodedata.category(char)
        if category.startswith("L") or category == "Nd":
            kept.append(char)
        elif char.isspace() or char == "-":
            kept.append("-")
    # Collapse repeated hyphens and trim them from the ends.
    return "-".join(part for part in "".join(kept).split("-") if part)
