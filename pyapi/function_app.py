"""Azure Functions entry point of the products API.

Registers one HTTP-triggered function per endpoint (Python v2 programming
model). Each function only passes the request on to RequestHandler.
"""

from pathlib import Path

import azure.functions as func

from handlers import RequestHandler

# ORDER_DIR is the folder order files are written to: order/ next to this file.
ORDER_DIR = Path(__file__).resolve().parent / "order"

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)
_handler = RequestHandler.create(ORDER_DIR)


@app.route(route="products", methods=[func.HttpMethod.GET])
def get_all_products(req: func.HttpRequest) -> func.HttpResponse:
    """GET /api/products: returns the product catalog."""
    return _handler.get_all_products(req)


@app.route(route="calculate-total-price", methods=[func.HttpMethod.POST])
def calculate_total_price(req: func.HttpRequest) -> func.HttpResponse:
    """POST /api/calculate-total-price: price of one product × quantity, with VAT."""
    return _handler.calculate_total_price(req)


@app.route(route="orders", methods=[func.HttpMethod.POST])
def create_order(req: func.HttpRequest) -> func.HttpResponse:
    """POST /api/orders: checks, prices and saves an order."""
    return _handler.create_order(req)
