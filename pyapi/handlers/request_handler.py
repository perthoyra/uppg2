"""RequestHandler: the product catalog and the three endpoints of the API."""

import json
import logging
from datetime import datetime, timezone, tzinfo
from http import HTTPStatus
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import azure.functions as func

from handlers.error_handler import ErrorHandler
from handlers.errors import RequestError
from handlers.json_handler import JsonHandler
from handlers.models import FieldSpec, OrderRequest, Product, ProductRequest
from handlers.order_handler import build_order
from handlers.pricing import TotalPrice, TotalTooLargeError, add_vat, line_net_cents
from handlers.validator import Validator
from storage import OrderWriter, StorageError

# ORDER_TIME_ZONE is the time zone of order dates, in file names and in the
# order file, so they do not depend on the server's time zone (UTC on Azure).
ORDER_TIME_ZONE = "Europe/Stockholm"

# CATALOG is the sample product catalog. Prices are in cents, excluding VAT.
CATALOG = (
    Product(id="1", name="Vetebröd", price_cents=499),
    Product(id="2", name="Lantbröd", price_cents=650),
    Product(id="3", name="Rågbröd", price_cents=575),
    Product(id="4", name="Fullkonsbröd", price_cents=775),
    Product(id="5", name="Surdegsbröd", price_cents=625),
)


class RequestHandler:
    """Holds the product catalog and its helpers and serves the HTTP endpoints.

    Create it with RequestHandler.create.
    """

    def __init__(
        self,
        products: tuple[Product, ...],
        orders: OrderWriter,
        order_time_zone: tzinfo,
        json_handler: JsonHandler,
        error_handler: ErrorHandler,
        validator: Validator,
    ) -> None:
        self._products = products
        self._orders = orders
        self._order_time_zone = order_time_zone
        self._json = json_handler
        self._errors = error_handler
        self._validator = validator

    @classmethod
    def create(cls, order_dir: Path) -> "RequestHandler":
        """Returns a RequestHandler with the sample catalog and its helpers,
        writing order files to order_dir.
        """
        json_handler = JsonHandler()
        return cls(
            products=CATALOG,
            orders=OrderWriter(order_dir),
            order_time_zone=_load_order_time_zone(),
            json_handler=json_handler,
            error_handler=ErrorHandler(json_handler),
            validator=Validator(),
        )

    def get_all_products(self, req: func.HttpRequest) -> func.HttpResponse:
        """Handles GET /api/products."""
        return self._json.write(HTTPStatus.OK, [product.to_json() for product in self._products])

    def calculate_total_price(self, req: func.HttpRequest) -> func.HttpResponse:
        """Handles POST /api/calculate-total-price: the price of one product ×
        quantity, with VAT added.
        """
        try:
            request = ProductRequest.from_json(self._read_request(req, ProductRequest.FIELDS))
            self._validator.validate_product_request(request)
            product = self._find_product(request.product_id)
            if product is None:
                quoted = json.dumps(request.product_id, ensure_ascii=False)
                raise RequestError(f"product {quoted} was not found")
            total = add_vat(line_net_cents(product.price_cents, request.quantity))
        except RequestError as error:
            return self._errors.write(error.status, str(error))
        except TotalTooLargeError as error:
            return self._errors.write(HTTPStatus.BAD_REQUEST, str(error))
        return self._json.write(HTTPStatus.OK, total.to_json())

    def create_order(self, req: func.HttpRequest) -> func.HttpResponse:
        """Handles POST /api/orders: checks the order against the catalog, prices
        it, has the OrderWriter save it and returns the file name and totals.
        """
        try:
            request = OrderRequest.from_json(self._read_request(req, OrderRequest.FIELDS))
            self._validator.validate_order_request(request)
            order = build_order(request, self._find_product, datetime.now(self._order_time_zone))
        except RequestError as error:
            return self._errors.write(error.status, str(error))
        except TotalTooLargeError as error:
            return self._errors.write(HTTPStatus.BAD_REQUEST, str(error))

        try:
            file_name = self._orders.write(order)
        except (OSError, StorageError):
            logging.exception("write order")
            return self._errors.write(HTTPStatus.INTERNAL_SERVER_ERROR, "could not save order")

        totals = TotalPrice(net_cents=order.price_excl_vat_cents, vat_cents=order.vat_cents)
        return self._json.write(HTTPStatus.CREATED, {"orderFile": file_name, **totals.to_json()})

    def _read_request(self, req: func.HttpRequest, fields: FieldSpec) -> dict[str, Any]:
        """Reads the body, parses it and checks its JSON shape against fields.

        Raises RequestError (or BodyTooLargeError) on failure.
        """
        data = self._json.read_body(req)
        self._validator.validate_body(data)
        return self._validator.validate_json(self._json.decode(data), fields)

    def _find_product(self, product_id: str) -> Product | None:
        return next((p for p in self._products if p.id == product_id), None)


def _load_order_time_zone() -> tzinfo:
    """Returns ORDER_TIME_ZONE, or the server's time zone if it cannot be loaded."""
    try:
        return ZoneInfo(ORDER_TIME_ZONE)
    except ZoneInfoNotFoundError:
        logging.warning("load time zone %s failed, using server time zone", ORDER_TIME_ZONE)
        return datetime.now().astimezone().tzinfo or timezone.utc
