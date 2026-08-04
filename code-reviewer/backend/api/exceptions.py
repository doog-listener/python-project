"""
Custom exception handler.

WHAT THIS FILE DOES:
By default DRF error responses have slightly different shapes depending on
what went wrong. This wraps EVERY error (validation errors, permission
errors, throttling, 404s, uncaught exceptions) into one consistent JSON
shape so the frontend JavaScript can always do `response.error` /
`response.detail` without guessing:

    { "error": true, "detail": "...", "status_code": 400 }
"""
import logging

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            "error": True,
            "detail": response.data,
            "status_code": response.status_code,
        }
        return response

    # Anything DRF didn't recognise (unexpected server errors) -> log it and
    # return a generic 500 instead of leaking a stack trace to the client.
    logger.exception("Unhandled exception in API view: %s", exc)
    return Response(
        {"error": True, "detail": "An unexpected server error occurred.", "status_code": 500},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
