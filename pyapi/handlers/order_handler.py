"""Turning a checked order request into a priced storage.Order."""

import json
from collections.abc import Callable
from datetime import datetime

from handlers.errors import RequestError
from handlers.models import OrderRequest, Product
from handlers.pricing import MAX_NET_CENTS, VAT_PERCENT, TotalTooLargeError, add_vat, line_net_cents
from storage import Order, OrderLine


def build_order(
    request: OrderRequest,
    find_product: Callable[[str], Product | None],
    date: datetime,
) -> Order:
    """Looks up every product, prices the lines and the order, and returns the order.

    VAT is added once, on the summed net amount. Raises RequestError for an
    unknown product and TotalTooLargeError if the total would be too large.
    """
    lines: list[OrderLine] = []
    order_net_cents = 0
    for index, item in enumerate(request.products):
        product = find_product(item.product_id)
        if product is None:
            quoted = json.dumps(item.product_id, ensure_ascii=False)
            raise RequestError(f"products[{index}]: product {quoted} was not found")
        net_cents = line_net_cents(product.price_cents, item.quantity)
        if net_cents > MAX_NET_CENTS - order_net_cents:
            raise TotalTooLargeError()
        order_net_cents += net_cents
        lines.append(
            OrderLine(
                product_id=product.id,
                name=product.name,
                quantity=item.quantity,
                unit_price_cents=product.price_cents,
                line_total_cents=net_cents,
            )
        )

    totals = add_vat(order_net_cents)
    return Order(
        first_name=request.first_name,
        last_name=request.last_name,
        street_address=request.street_address,
        postal_code=request.postal_code,
        city=request.city,
        lines=tuple(lines),
        price_excl_vat_cents=totals.net_cents,
        vat_percent=VAT_PERCENT,
        vat_cents=totals.vat_cents,
        total_price_cents=totals.total_cents,
        date=date,
    )
