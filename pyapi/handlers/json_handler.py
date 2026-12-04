"""Reading JSON request bodies and writing JSON responses."""

import json
from http import HTTPStatus
from typing import Any

import azure.functions as func

from handlers.errors import BodyTooLargeError, RequestError

# MAX_BODY_BYTES is the largest request body, in bytes, the API will read.
MAX_BODY_BYTES = 1 << 20  # 1 MB

# INVALID_JSON_MESSAGE is the error for a body that is not one valid JSON value.
INVALID_JSON_MESSAGE = "invalid JSON body: body must be a single valid JSON value"


class JsonHandler:
    """Reads JSON request bodies and writes JSON responses."""

    def read_body(self, req: func.HttpRequest) -> bytes:
        """Returns the request body.

        Raises BodyTooLargeError if it is larger than MAX_BODY_BYTES.
        """
        body = req.get_body()
        if len(body) > MAX_BODY_BYTES:
            raise BodyTooLargeError("request body is too large")
        return body

    def decode(self, data: bytes) -> Any:
        """Parses data as a single UTF-8 JSON value.

        NaN and Infinity are refused, as they are not valid JSON.
        Raises RequestError if data is not valid JSON.
        """
        try:
            return json.loads(data.decode("utf-8"), parse_constant=_reject_constant)
        except (UnicodeDecodeError, ValueError, RecursionError) as error:
            raise RequestError(INVALID_JSON_MESSAGE) from error

    def write(self, status: HTTPStatus, value: Any) -> func.HttpResponse:
        """Returns value as a compact UTF-8 JSON response with the given status code."""
        body = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return func.HttpResponse(
            body,
            status_code=int(status),
            mimetype="application/json",
            charset="utf-8",
        )


def _reject_constant(name: str) -> Any:
    raise ValueError(f"{name} is not valid JSON")
