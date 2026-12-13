from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.habits.services import get_user_local_date
from common.responses import error_response, success_response
from .services import build_calendar_grid, build_dashboard_summary


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get daily dashboard summary", responses=OpenApiTypes.OBJECT, tags=["Dashboard"])
    def get(self, request):
        range_name = request.query_params.get("range", "today")
        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")
        try:
            data = build_dashboard_summary(
                request.user,
                range_name=range_name,
                start_str=start_str,
                end_str=end_str,
                serializer_context={"request": request},
            )
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")
        return success_response(data=data, message="Dashboard summary retrieved successfully.")


class CalendarView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get monthly habit calendar indicators", responses=OpenApiTypes.OBJECT, tags=["Dashboard"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        try:
            year = int(request.query_params.get("year", local_today.year))
            month = int(request.query_params.get("month", local_today.month))
            if month < 1 or month > 12:
                raise ValueError("month out of range")
        except ValueError:
            return error_response(message="Invalid year or month parameter.")

        habit_id = request.query_params.get("habit_id")
        days = build_calendar_grid(request.user, year=year, month=month, habit_id=habit_id)
        return success_response(
            data={"year": year, "month": month, "days": days},
            message="Calendar history retrieved successfully.",
        )
