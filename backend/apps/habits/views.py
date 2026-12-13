from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from common.permissions import IsOwner
from common.responses import success_response
from .models import Habit, HabitCategory, HabitLog, HabitSchedule, SyncOperation
from .selectors import get_scheduled_habits_for_date, get_user_categories, get_user_habits
from .serializers import (
    HabitCategorySerializer,
    HabitLogInputSerializer,
    HabitLogSerializer,
    HabitScheduleSerializer,
    HabitSerializer,
    TodayHabitSerializer,
)
from .services import create_habit_with_schedule, get_user_local_date, record_habit_log


class HabitCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = HabitCategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return HabitCategory.objects.none()
        return get_user_categories(self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, is_system=False)

    def perform_update(self, serializer):
        if serializer.instance.is_system or serializer.instance.user_id != self.request.user.id:
            raise PermissionDenied("System categories cannot be modified.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.is_system or instance.user_id != self.request.user.id:
            raise PermissionDenied("System categories cannot be deleted.")
        instance.delete()


class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    filterset_fields = ["status", "category", "priority", "tracking_type"]
    ordering_fields = ["created_at", "name", "priority", "start_date"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Habit.objects.none()
        return get_user_habits(self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)
        schedule_data = validated.pop("schedule", None)
        habit = create_habit_with_schedule(
            user=request.user,
            habit_data=validated,
            schedule_data=schedule_data,
        )
        output = self.get_serializer(habit)
        return success_response(
            data=output.data,
            message="Habit created successfully.",
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        habit = self.get_object()
        return success_response(
            data=self.get_serializer(habit).data,
            message="Habit retrieved successfully.",
        )

    def partial_update(self, request, *args, **kwargs):
        habit = self.get_object()
        serializer = self.get_serializer(habit, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        validated = dict(serializer.validated_data)
        schedule_data = validated.pop("schedule", None)
        for attr, val in validated.items():
            setattr(habit, attr, val)
        habit.save()

        if schedule_data is not None:
            latest = habit.schedules.first()
            if latest:
                for attr, val in schedule_data.items():
                    setattr(latest, attr, val)
                latest.save()
            else:
                schedule_data.setdefault("effective_from", habit.start_date)
                HabitSchedule.objects.create(habit=habit, **schedule_data)

        habit.refresh_from_db()
        return success_response(
            data=self.get_serializer(habit).data,
            message="Habit updated successfully.",
        )

    def destroy(self, request, *args, **kwargs):
        habit = self.get_object()
        hard = request.query_params.get("hard", "false").lower() == "true"
        if hard:
            habit.delete()
            return success_response(message="Habit deleted permanently.")
        habit.status = Habit.Status.ARCHIVED
        habit.save(update_fields=["status", "updated_at"])
        return success_response(
            data=self.get_serializer(habit).data,
            message="Habit archived successfully.",
        )

    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        habit = self.get_object()
        habit.status = Habit.Status.PAUSED
        habit.save(update_fields=["status", "updated_at"])
        return success_response(data=self.get_serializer(habit).data, message="Habit paused.")

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        habit = self.get_object()
        habit.status = Habit.Status.ACTIVE
        habit.save(update_fields=["status", "updated_at"])
        return success_response(data=self.get_serializer(habit).data, message="Habit resumed.")

    @action(detail=True, methods=["post"])
    def archive(self, request, pk=None):
        habit = self.get_object()
        habit.status = Habit.Status.ARCHIVED
        habit.save(update_fields=["status", "updated_at"])
        return success_response(data=self.get_serializer(habit).data, message="Habit archived.")

    @extend_schema(responses=TodayHabitSerializer(many=True), summary="Get today's scheduled habits", tags=["Habits"])
    @action(detail=False, methods=["get"])
    def today(self, request):
        local_date = get_user_local_date(request.user)
        scheduled = get_scheduled_habits_for_date(request.user, local_date)
        payload = [
            {
                "habit": self.get_serializer(habit).data,
                "today_log": HabitLogSerializer(log).data if log else None,
            }
            for habit, log in scheduled
        ]
        return success_response(
            data={"date": local_date.isoformat(), "habits": payload},
            message="Today's scheduled habits retrieved successfully.",
        )

    @action(detail=True, methods=["get", "post"], url_path="logs")
    def logs(self, request, pk=None):
        habit = self.get_object()
        if request.method == "GET":
            qs = HabitLog.objects.filter(habit=habit).select_related("habit")
            start = request.query_params.get("start")
            end = request.query_params.get("end")
            if start:
                qs = qs.filter(log_date__gte=start)
            if end:
                qs = qs.filter(log_date__lte=end)
            page = self.paginate_queryset(qs)
            if page is not None:
                return self.get_paginated_response(HabitLogSerializer(page, many=True).data)
            return success_response(data=HabitLogSerializer(qs, many=True).data)

        input_ser = HabitLogInputSerializer(data=request.data)
        input_ser.is_valid(raise_exception=True)
        v = input_ser.validated_data
        log = record_habit_log(
            user=request.user,
            habit=habit,
            log_date=v.get("log_date"),
            status_value=v.get("status"),
            actual_value=v.get("actual_value"),
            note=v.get("note", ""),
            increment=v.get("increment", False),
        )
        habit.refresh_from_db()
        return success_response(
            data={
                "log": HabitLogSerializer(log).data,
                "habit": self.get_serializer(habit).data,
            },
            message="Habit progress recorded successfully.",
        )

    @action(detail=True, methods=["post"], url_path="complete")
    def complete(self, request, pk=None):
        return self.logs(request, pk=pk)

    @action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        return self.logs(request, pk=pk)

    @action(detail=False, methods=["post"], url_path="sync")
    def sync(self, request):
        """Process offline queued habit log mutations idempotently by operation_id."""
        operations = request.data.get("operations", [])
        results = []
        for op in operations:
            op_id = str(op.get("operation_id") or "").strip()
            habit_id = op.get("habit_id")
            if not op_id or not habit_id:
                continue

            existing_op = SyncOperation.objects.filter(user=request.user, operation_id=op_id).first()
            if existing_op:
                results.append({"operation_id": op_id, "replayed": True, **existing_op.response_payload})
                continue

            habit = Habit.objects.filter(pk=habit_id, user=request.user).first()
            if not habit:
                results.append({"operation_id": op_id, "status": "error", "message": "Habit not found."})
                continue

            input_ser = HabitLogInputSerializer(data=op.get("payload", {}))
            input_ser.is_valid(raise_exception=True)
            v = input_ser.validated_data
            log = record_habit_log(
                user=request.user,
                habit=habit,
                log_date=v.get("log_date"),
                status_value=v.get("status"),
                actual_value=v.get("actual_value"),
                note=v.get("note", ""),
                increment=v.get("increment", False),
            )
            payload = {"status": "synced", "log": HabitLogSerializer(log).data}
            SyncOperation.objects.create(user=request.user, operation_id=op_id, response_payload=payload)
            results.append({"operation_id": op_id, "replayed": False, **payload})

        return success_response(data={"results": results}, message="Offline operations synchronized.")
