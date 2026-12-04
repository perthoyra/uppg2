"""The product catalog type and the request bodies of the API.

Each request type has FIELDS: its JSON field names and the type each must have.
validator.Validator.validate_json checks a parsed body against FIELDS before
from_json turns it into the request type. A list holding one FIELDS dict means
"an array of objects with these fields".
"""

from dataclasses import dataclass
from typing import Any, ClassVar

from handlers.pricing import cents_to_amount

# FieldSpec maps JSON field names to str, int or [FieldSpec] (array of objects).
FieldSpec = dict[str, Any]


@dataclass(frozen=True)
class Product:
    """A product in the catalog. The price is in whole cents, excluding VAT."""

    id: str
    name: str
    price_cents: int

    def to_json(self) -> dict[str, Any]:
        """Returns the product as it is sent by GET /api/products."""
        return {"id": self.id, "name": self.name, "price": cents_to_amount(self.price_cents)}


@dataclass(frozen=True)
class ProductRequest:
    """Body of POST /api/calculate-total-price, and one product of an order."""

    FIELDS: ClassVar[FieldSpec] = {"productId": str, "quantity": int}

    product_id: str
    quantity: int

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> "ProductRequest":
        """Builds the request from a body checked against FIELDS.

        A missing field gets an empty value, which the value checks then refuse.
        """
        return cls(product_id=value.get("productId", ""), quantity=value.get("quantity", 0))


@dataclass(frozen=True)
class OrderRequest:
    """Body of POST /api/orders."""

    FIELDS: ClassVar[FieldSpec] = {
        "firstName": str,
        "lastName": str,
        "streetAddress": str,
        "postalCode": str,
        "city": str,
        "products": [ProductRequest.FIELDS],
    }

    first_name: str
    last_name: str
    street_address: str
    postal_code: str
    city: str
    products: tuple[ProductRequest, ...]

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> "OrderRequest":
        """Builds the request from a body checked against FIELDS.

        A missing field gets an empty value, which the value checks then refuse.
        """
        return cls(
            first_name=value.get("firstName", ""),
            last_name=value.get("lastName", ""),
            street_address=value.get("streetAddress", ""),
            postal_code=value.get("postalCode", ""),
            city=value.get("city", ""),
            products=tuple(ProductRequest.from_json(p) for p in value.get("products", [])),
        )
