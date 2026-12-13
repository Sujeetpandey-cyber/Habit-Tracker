import io
import textwrap
from datetime import date, timedelta

from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from apps.habits.services import get_user_local_date
from common.permissions import IsOwner
from common.responses import error_response, success_response
from .models import JournalEntry, MoodLog
from .serializers import JournalEntrySerializer, MoodLogSerializer, count_words


class JournalEntryViewSet(viewsets.ModelViewSet):
    serializer_class = JournalEntrySerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return JournalEntry.objects.none()
        local_today = get_user_local_date(self.request.user)
        one_year_ago = local_today - timedelta(days=365)
        qs = JournalEntry.objects.filter(user=self.request.user)
        search = self.request.query_params.get("search")
        start = self.request.query_params.get("start")
        end = self.request.query_params.get("end")
        if start:
            qs = qs.filter(entry_date__gte=start)
        elif not search:
            qs = qs.filter(entry_date__gte=one_year_ago)
        if end:
            qs = qs.filter(entry_date__lte=end)
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(content__icontains=search))
        return qs

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        entry = serializer.save(user=request.user)
        return success_response(
            data=self.get_serializer(entry).data,
            message="Journal entry created.",
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        return success_response(data=self.get_serializer(self.get_object()).data)

    def partial_update(self, request, *args, **kwargs):
        serializer = self.get_serializer(self.get_object(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Journal entry updated.")

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Journal entry deleted.")

    @extend_schema(summary="Export journal records as PDF", responses=OpenApiTypes.BINARY, tags=["Journal"])
    @action(detail=False, methods=["get"], url_path="export")
    def export_pdf(self, request):
        local_today = get_user_local_date(request.user)
        start_str = request.query_params.get("start")
        end_str = request.query_params.get("end")
        try:
            start = date.fromisoformat(start_str) if start_str else local_today - timedelta(days=365)
            end = date.fromisoformat(end_str) if end_str else local_today
        except ValueError:
            return error_response(message="Invalid date format. Use YYYY-MM-DD.")

        entries = JournalEntry.objects.filter(
            user=request.user,
            entry_date__gte=start,
            entry_date__lte=end,
        ).order_by("-entry_date", "-created_at")

        buf = io.BytesIO()
        pdf = canvas.Canvas(buf, pagesize=letter)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(50, 750, "HabitFlow Student Journal Archive")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, 732, f"Period: {start.isoformat()} to {end.isoformat()} | Entries: {entries.count()}")

        y = 700
        for entry in entries:
            if y < 100:
                pdf.showPage()
                y = 745
            pdf.setFont("Helvetica-Bold", 11)
            header = f"{entry.entry_date.isoformat()} - {entry.title or 'Daily Reflection'} [{entry.mood or 'neutral'}] ({count_words(entry.content)} words)"
            pdf.drawString(50, y, header[:95])
            y -= 16
            pdf.setFont("Helvetica", 10)
            for line in textwrap.wrap(entry.content, width=88):
                if y < 60:
                    pdf.showPage()
                    y = 745
                    pdf.setFont("Helvetica", 10)
                pdf.drawString(55, y, line)
                y -= 14
            y -= 10

        pdf.save()
        buf.seek(0)
        response = HttpResponse(buf.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="habitflow-journal-{start}-{end}.pdf"'
        return response


class MoodLogViewSet(viewsets.ModelViewSet):
    serializer_class = MoodLogSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return MoodLog.objects.none()
        return MoodLog.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        data = dict(request.data)
        data.setdefault("recorded_at", timezone.now().isoformat())
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        mood = serializer.save(user=request.user)
        return success_response(
            data=self.get_serializer(mood).data,
            message="Mood recorded.",
            status_code=status.HTTP_201_CREATED,
        )
