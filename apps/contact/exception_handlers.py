import logging

from rest_framework.views import exception_handler
from rest_framework.response import Response

logger = logging.getLogger("apps.contact")


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled exception in API", exc_info=exc)
        return Response({"detail": "Internal server error"}, status=500)

    logger.warning("API exception: %s %s", exc.__class__.__name__, getattr(response, "data", {}))
    return response
