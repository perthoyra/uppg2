"""Checks of all request input: the raw body, its JSON shape and its values."""

import unicodedata
from typing import Any

from handlers.errors import RequestError
from handlers.models import FieldSpec, OrderRequest, ProductRequest
from storage import file_name_part

# MAX_TEXT_LENGTH is the longest a customer text field may be, in characters.
MAX_TEXT_LENGTH = 100

# MIN_INT64 and MAX_INT64 bound JSON integers, so quantities stay in the
# range the earlier Go version accepted.
MIN_INT64 = -(2**63)
MAX_INT64 = 2**63 - 1


class Validator:
    """Checks all request input. Every check raises RequestError on failure."""

    def validate_body(self, data: bytes) -> None:
        """Checks that the body is not empty or only whitespace."""
        if not data.strip():
            raise RequestError("request body is required")

    def validate_json(self, value: Any, fields: FieldSpec) -> dict[str, Any]:
        """Checks that a parsed body is a JSON object with only the given fields,
        each of the given type, and returns it.

        Missing fields are allowed: the value checks refuse empty values.
        """
        self._check_object(value, fields, path="")
        return value

    def validate_product_request(self, request: ProductRequest) -> None:
        """Checks the values in the body of POST /api/calculate-total-price."""
        if request.product_id == "":
            raise RequestError("productId is required")
        if request.quantity <= 0:
            raise RequestError("quantity must be greater than zero")

    def validate_order_request(self, request: OrderRequest) -> None:
        """Checks the values in the body of POST /api/orders."""
        fields = (
            ("firstName", request.first_name),
            ("lastName", request.last_name),
            ("streetAddress", request.street_address),
            ("postalCode", request.postal_code),
            ("city", request.city),
        )
        for name, value in fields:
            validate_text(name, value)
        if not file_name_part(request.first_name) or not file_name_part(request.last_name):
            raise RequestError("firstName and lastName must contain at least one letter or digit")

        if not request.products:
            raise RequestError("products must contain at least one product")
        for index, product in enumerate(request.products):
            try:
                self.validate_product_request(product)
            except RequestError as error:
                raise RequestError(f"products[{index}]: {error}") from error

    def _check_object(self, value: Any, fields: FieldSpec, path: str) -> None:
        if not isinstance(value, dict):
            raise _invalid_json(f"{path or 'body'} must be a JSON object")
        prefix = f"{path}." if path else ""
        for key in value:
            if key not in fields:
                raise _invalid_json(f'unknown field "{prefix}{key}"')
        for key, expected in fields.items():
            if key in value:
                self._check_value(value[key], expected, prefix + key)

    def _check_value(self, value: Any, expected: Any, name: str) -> None:
        if isinstance(expected, list):
            if not isinstance(value, list):
                raise _invalid_json(f"{name} must be an array")
            for index, item in enumerate(value):
                self._check_object(item, expected[0], f"{name}[{index}]")
        elif expected is int:
            # bool is a subclass of int in Python, but true/false is not a number.
            if not isinstance(value, int) or isinstance(value, bool):
                raise _invalid_json(f"{name} must be an integer")
            if not MIN_INT64 <= value <= MAX_INT64:
                raise _invalid_json(f"{name} is out of range")
        elif expected is str:
            if not isinstance(value, str):
                raise _invalid_json(f"{name} must be a string")
        else:
            raise TypeError(f"unsupported field type for {name}: {expected!r}")


def validate_text(name: str, value: str) -> None:
    """Checks that a required text field is not blank, not too long and has no
    control characters (such as line breaks) that would break the order file.
    """
    if not value.strip():
        raise RequestError(f"{name} is required")
    if len(value) > MAX_TEXT_LENGTH:
        raise RequestError(f"{name} must be at most {MAX_TEXT_LENGTH} characters")
    if any(unicodedata.category(char) == "Cc" for char in value):
        raise RequestError(f"{name} must not contain control characters")


def _invalid_json(message: str) -> RequestError:
    return RequestError(f"invalid JSON body: {message}")
