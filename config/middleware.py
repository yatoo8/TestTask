import json
import logging
import time

from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger("request")


class RequestLogMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request._start_time = time.time()
        return None

    def process_response(self, request, response):
        duration_ms = round((time.time() - getattr(request, "_start_time", time.time())) * 1000, 2)
        remote_ip = request.headers.get("X-Forwarded-For", request.META.get("REMOTE_ADDR", "unknown"))
        message = {
            "method": request.method,
            "path": request.get_full_path(),
            "status": response.status_code,
            "remote_ip": remote_ip,
            "duration_ms": duration_ms,
        }
        if request.method in ("POST", "PUT", "PATCH"):
            try:
                message["body"] = request.body.decode("utf-8")[:500]
            except Exception:
                message["body"] = "<unreadable>"
        logger.info(json.dumps(message, ensure_ascii=False))
        return response

    def process_exception(self, request, exception):
        logger.exception("Unhandled exception during request processing", exc_info=exception)
        return None
