import logging

from django.db import connections
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from common.responses import error_response, success_response

logger = logging.getLogger("habitflow.request")


class HealthCheckView(APIView):
    """Verify service and database readiness."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(summary="Health check", responses=OpenApiTypes.OBJECT, tags=["System"])
    def get(self, request):
        try:
            with connections["default"].cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            logger.exception("Health check database query failed")
            return error_response(
                message="Database health check failed.",
                status_code=503,
            )

        return success_response(
            data={"status": "healthy", "database": "connected"},
            message="HabitFlow API is healthy.",
        )
