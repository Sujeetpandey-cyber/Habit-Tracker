from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.goals.models import Goal
from apps.habits.models import Habit
from common.permissions import IsOwner
from common.responses import success_response
from .models import TimerPreset, TimerSession
from .serializers import CreateTimerSessionSerializer, TimerPresetSerializer, TimerSessionSerializer
from .services import (
    cancel_timer_session,
    complete_timer_session,
    pause_timer_session,
    record_stopwatch_lap,
    resume_timer_session,
    start_timer_session,
)


class TimerSessionViewSet(viewsets.ModelViewSet):
    serializer_class = TimerSessionSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    filterset_fields = ["timer_type", "status", "habit", "goal"]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return TimerSession.objects.none()
        return TimerSession.objects.filter(user=self.request.user).select_related("habit", "goal")

    def create(self, request, *args, **kwargs):
        serializer = CreateTimerSessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        v = serializer.validated_data

        habit = None
        if v.get("habit_id"):
            habit = Habit.objects.filter(pk=v["habit_id"], user=request.user).first()
            if not habit:
                raise ValidationError({"habit_id": ["Habit not found."]})

        goal = None
        if v.get("goal_id"):
            goal = Goal.objects.filter(pk=v["goal_id"], user=request.user).first()
            if not goal:
                raise ValidationError({"goal_id": ["Goal not found."]})

        session = start_timer_session(
            user=request.user,
            timer_type=v["timer_type"],
            habit=habit,
            goal=goal,
            planned_duration_seconds=v.get("planned_duration_seconds"),
            pomodoro_phase=v.get("pomodoro_phase", ""),
            notes=v.get("notes", ""),
        )
        return success_response(
            data=TimerSessionSerializer(session).data,
            message="Timer session started.",
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        return success_response(
            data=self.get_serializer(self.get_object()).data,
            message="Timer session retrieved.",
        )

    def partial_update(self, request, *args, **kwargs):
        session = self.get_object()
        serializer = self.get_serializer(session, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Timer session updated.")

    def destroy(self, request, *args, **kwargs):
        session = self.get_object()
        if session.status == TimerSession.Status.RUNNING:
            raise ValidationError({"status": ["Pause or cancel the running session before deleting it."]})
        session.delete()
        return success_response(message="Timer session deleted.")

    @action(detail=False, methods=["get"])
    def active(self, request):
        session = (
            TimerSession.objects.filter(
                user=request.user,
                status__in=[TimerSession.Status.RUNNING, TimerSession.Status.PAUSED],
            )
            .select_related("habit")
            .first()
        )
        return success_response(
            data=TimerSessionSerializer(session).data if session else None,
            message="Active session status retrieved.",
        )

    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        session = pause_timer_session(self.get_object().id, request.user)
        return success_response(data=TimerSessionSerializer(session).data, message="Timer paused.")

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        session = resume_timer_session(self.get_object().id, request.user)
        return success_response(data=TimerSessionSerializer(session).data, message="Timer resumed.")

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        session = complete_timer_session(self.get_object().id, request.user)
        return success_response(data=TimerSessionSerializer(session).data, message="Timer completed.")

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        session = cancel_timer_session(self.get_object().id, request.user)
        return success_response(data=TimerSessionSerializer(session).data, message="Timer cancelled.")

    @action(detail=True, methods=["post"])
    def lap(self, request, pk=None):
        session = record_stopwatch_lap(self.get_object().id, request.user)
        return success_response(data=TimerSessionSerializer(session).data, message="Lap recorded.")


class TimerPresetViewSet(viewsets.ModelViewSet):
    serializer_class = TimerPresetSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return TimerPreset.objects.none()
        return TimerPreset.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        return success_response(data=self.get_serializer(self.get_object()).data)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return success_response(
            data=serializer.data,
            message="Timer preset created.",
            status_code=status.HTTP_201_CREATED,
        )
