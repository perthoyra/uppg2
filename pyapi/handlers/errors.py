"""Exceptions for requests the API refuses. Each carries its HTTP status code."""

from http import HTTPStatus


class RequestError(Exception):
    """A request the API refuses. The message is sent to the client as is."""

    status = HTTPStatus.BAD_REQUEST


class BodyTooLargeError(RequestError):
    """The request body is larger than json_handler.MAX_BODY_BYTES."""

    status = HTTPStatus.REQUEST_ENTITY_TOO_LARGE
