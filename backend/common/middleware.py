import logging
import uuid


class RequestIDMiddleware:
    """Attach a correlation X-Request-ID header to every HTTP request and response."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.logger = logging.getLogger("habitflow.request")

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.request_id = request_id
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        self.logger.info(
            "request_id=%s method=%s path=%s status=%s",
            request_id,
            request.method,
            request.path,
            response.status_code,
        )
        return response
