from rest_framework import status
from rest_framework.response import Response


def success_response(
    data=None,
    message: str = "Request successful.",
    status_code: int = status.HTTP_200_OK,
) -> Response:
    """Return a standardized HabitFlow JSON success response."""
    payload = {
        "success": True,
        "message": message,
        "data": data,
    }
    return Response(payload, status=status_code)


def error_response(
    message: str = "Request failed.",
    errors=None,
    status_code: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    """Return a standardized HabitFlow JSON error response."""
    payload = {
        "success": False,
        "message": message,
        "errors": errors or {},
    }
    return Response(payload, status=status_code)
