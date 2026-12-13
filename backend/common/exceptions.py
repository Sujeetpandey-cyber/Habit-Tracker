from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Wrap DRF error responses in the standardized HabitFlow error envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, ValidationError):
        message = "Validation failed."
        errors = response.data
    else:
        detail = response.data.get("detail") if isinstance(response.data, dict) else None
        message = str(detail) if detail else "Request failed."
        errors = response.data if isinstance(response.data, dict) else {"detail": response.data}

    response.data = {
        "success": False,
        "message": message,
        "errors": errors,
    }
    return response
