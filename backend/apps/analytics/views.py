import csv
import io
from datetime import date, timedelta

from django.db.models import Count, Sum
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.habits.services import get_user_local_date
from apps.timer.models import TimerSession
from common.responses import error_response, success_response
from .services import (
    compute_category_performance,
    compute_habit_performance_list,
    compute_period_habit_stats,
)


class DailyAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get daily analytics", responses=OpenApiTypes.OBJECT, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        date_str = request.query_params.get("date")
        try:
            target = date.fromisoformat(date_str) if date_str else local_today
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")
        data = compute_period_habit_stats(request.user, target, target)
        return success_response(data=data, message="Daily analytics retrieved successfully.")


class WeeklyAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get weekly analytics", responses=OpenApiTypes.OBJECT, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        start = local_today - timedelta(days=local_today.weekday())
        data = compute_period_habit_stats(request.user, start, local_today)
        return success_response(data=data, message="Weekly analytics retrieved successfully.")


class MonthlyAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get monthly analytics", responses=OpenApiTypes.OBJECT, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        start = local_today.replace(day=1)
        data = compute_period_habit_stats(request.user, start, local_today)
        return success_response(data=data, message="Monthly analytics retrieved successfully.")


class HabitAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get per-habit analytics", responses=OpenApiTypes.OBJECT, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")
        try:
            start = date.fromisoformat(start_str) if start_str else local_today - timedelta(days=29)
            end = date.fromisoformat(end_str) if end_str else local_today
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")
        data = compute_habit_performance_list(request.user, start, end)
        return success_response(data=data, message="Habit analytics retrieved successfully.")


class FocusTimeAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get focus time statistics", responses=OpenApiTypes.OBJECT, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")
        try:
            start = date.fromisoformat(start_str) if start_str else local_today - timedelta(days=29)
            end = date.fromisoformat(end_str) if end_str else local_today
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")

        completed = TimerSession.objects.filter(
            user=request.user,
            status=TimerSession.Status.COMPLETED,
            started_at__date__gte=start,
            started_at__date__lte=end,
        )
        totals = completed.aggregate(
            total_seconds=Sum("accumulated_seconds"),
            sessions_completed=Count("id"),
        )
        by_type = list(
            completed.values("timer_type")
            .order_by()
            .annotate(
                total_seconds=Sum("accumulated_seconds"),
                sessions=Count("id"),
            )
        )
        return success_response(
            data={
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "total_seconds": totals["total_seconds"] or 0,
                "sessions_completed": totals["sessions_completed"] or 0,
                "by_type": by_type,
            },
            message="Focus time analytics retrieved successfully.",
        )


class CategoryAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Get category-wise habit performance", responses=OpenApiTypes.OBJECT, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")
        try:
            start = date.fromisoformat(start_str) if start_str else local_today - timedelta(days=29)
            end = date.fromisoformat(end_str) if end_str else local_today
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")
        data = compute_category_performance(request.user, start, end)
        return success_response(data=data, message="Category analytics retrieved successfully.")


class AnalyticsExportView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Export habit analytics report as CSV or PDF", responses=OpenApiTypes.BINARY, tags=["Analytics"])
    def get(self, request):
        local_today = get_user_local_date(request.user)
        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")
        export_format = request.query_params.get("file_format", "csv").lower()
        try:
            start = date.fromisoformat(start_str) if start_str else local_today - timedelta(days=29)
            end = date.fromisoformat(end_str) if end_str else local_today
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")

        stats = compute_period_habit_stats(request.user, start, end)
        if export_format == "pdf":
            buf = io.BytesIO()
            pdf = canvas.Canvas(buf, pagesize=letter)
            pdf.setFont("Helvetica-Bold", 16)
            pdf.drawString(50, 750, "HabitFlow Productivity Report")
            pdf.setFont("Helvetica", 11)
            pdf.drawString(50, 725, f"Period: {start.isoformat()} to {end.isoformat()}")
            pdf.drawString(
                50,
                705,
                f"Completion Rate: {stats['completion_percentage']}% ({stats['completed_habits']}/{stats['scheduled_habits']})",
            )
            pdf.drawString(50, 685, f"Total Focus Hours: {round(stats['total_focus_seconds'] / 3600, 2)} hrs")

            y = 650
            pdf.setFont("Helvetica-Bold", 10)
            pdf.drawString(50, y, "Date")
            pdf.drawString(160, y, "Scheduled")
            pdf.drawString(240, y, "Completed")
            pdf.drawString(320, y, "Completion %")
            pdf.setFont("Helvetica", 10)
            y -= 18
            for row in stats["daily_breakdown"][:30]:
                if y < 60:
                    pdf.showPage()
                    y = 740
                pdf.drawString(50, y, row["date"])
                pdf.drawString(160, y, str(row["scheduled"]))
                pdf.drawString(240, y, str(row["completed"]))
                pdf.drawString(320, y, f"{row['completion_percentage']}%")
                y -= 16
            pdf.save()
            buf.seek(0)
            response = HttpResponse(buf.getvalue(), content_type="application/pdf")
            response["Content-Disposition"] = f'attachment; filename="habitflow-report-{start}-{end}.pdf"'
            return response

        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f'attachment; filename="habitflow-report-{start}-{end}.csv"'
        writer = csv.writer(response)
        writer.writerow(["Date", "Scheduled Habits", "Completed Habits", "Completion Percentage"])
        for row in stats["daily_breakdown"]:
            writer.writerow([row["date"], row["scheduled"], row["completed"], row["completion_percentage"]])
        return response
