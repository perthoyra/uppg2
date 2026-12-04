"""Writing JSON error responses."""

from http import HTTPStatus

import azure.functions as func

from handlers.json_handler import JsonHandler


class ErrorHandler:
    """Writes error responses as JSON: {"error": "..."}."""

    def __init__(self, json_handler: JsonHandler) -> None:
        self._json = json_handler

    def write(self, status: HTTPStatus, message: str) -> func.HttpResponse:
        """Returns message as a JSON error response with the given status code."""
        return self._json.write(status, {"error": message})
