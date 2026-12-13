from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.habits.models import Habit
from common.permissions import IsOwner
from common.responses import success_response
from .models import Goal, GoalHabit, GoalMilestone, ImportantEvent, TodoTask
from .serializers import (
    GoalHabitSerializer,
    GoalMilestoneSerializer,
    GoalSerializer,
    ImportantEventSerializer,
    TodoTaskSerializer,
)


class GoalViewSet(viewsets.ModelViewSet):
    serializer_class = GoalSerializer
    permission_classes = [IsAuthenticated, IsOwner]
    filterset_fields = ["status", "priority", "measurement_method"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Goal.objects.none()
        return (
            Goal.objects.filter(user=self.request.user)
            .prefetch_related("milestones", "goal_habits__habit")
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        goal = serializer.save(user=request.user)
        return success_response(
            data=self.get_serializer(goal).data,
            message="Goal created successfully.",
            status_code=status.HTTP_201_CREATED,
        )

    def retrieve(self, request, *args, **kwargs):
        return success_response(data=self.get_serializer(self.get_object()).data)

    def partial_update(self, request, *args, **kwargs):
        goal = self.get_object()
        serializer = self.get_serializer(goal, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated_goal = serializer.save()
        if updated_goal.status == Goal.Status.COMPLETED:
            from apps.gamification.services import handle_goal_completed_rewards

            handle_goal_completed_rewards(user=request.user, goal=updated_goal)
        return success_response(data=serializer.data, message="Goal updated successfully.")

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Goal deleted successfully.")

    @action(detail=True, methods=["post"], url_path="milestones")
    def add_milestone(self, request, pk=None):
        goal = self.get_object()
        serializer = GoalMilestoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        milestone = serializer.save(goal=goal)
        return success_response(
            data=GoalMilestoneSerializer(milestone).data,
            message="Milestone added successfully.",
            status_code=status.HTTP_201_CREATED,
        )

    @extend_schema(
        parameters=[
            OpenApiParameter("milestone_id", OpenApiTypes.UUID, OpenApiParameter.PATH),
        ],
    )
    @action(detail=True, methods=["post"], url_path=r"milestones/(?P<milestone_id>[^/.]+)/toggle")
    def toggle_milestone(self, request, pk=None, milestone_id=None):
        goal = self.get_object()
        milestone = GoalMilestone.objects.filter(pk=milestone_id, goal=goal).first()
        if not milestone:
            raise ValidationError({"milestone_id": ["Milestone not found."]})
        if milestone.status == GoalMilestone.Status.COMPLETED:
            milestone.status = GoalMilestone.Status.PENDING
            milestone.completed_at = None
        else:
            milestone.status = GoalMilestone.Status.COMPLETED
            milestone.completed_at = timezone.now()
        milestone.save(update_fields=["status", "completed_at"])
        goal = self.get_queryset().get(pk=goal.pk)
        return success_response(
            data={
                "milestone": GoalMilestoneSerializer(milestone).data,
                "goal": self.get_serializer(goal).data,
            },
            message="Milestone status updated.",
        )

    @extend_schema(
        parameters=[OpenApiParameter("milestone_id", OpenApiTypes.UUID, OpenApiParameter.PATH)],
    )
    @action(detail=True, methods=["patch", "delete"], url_path=r"milestones/(?P<milestone_id>[^/.]+)")
    def milestone_detail(self, request, pk=None, milestone_id=None):
        goal = self.get_object()
        milestone = GoalMilestone.objects.filter(pk=milestone_id, goal=goal).first()
        if not milestone:
            raise ValidationError({"milestone_id": ["Milestone not found."]})
        if request.method == "DELETE":
            milestone.delete()
            return success_response(message="Milestone deleted.")
        serializer = GoalMilestoneSerializer(milestone, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Milestone updated.")

    @action(detail=True, methods=["post", "delete"], url_path="habits")
    def link_habit(self, request, pk=None):
        goal = self.get_object()
        habit_id = request.data.get("habit_id") or request.query_params.get("habit_id")
        habit = Habit.objects.filter(pk=habit_id, user=request.user).first()
        if not habit:
            raise ValidationError({"habit_id": ["Habit not found."]})

        if request.method == "DELETE":
            GoalHabit.objects.filter(goal=goal, habit=habit).delete()
            return success_response(message="Habit unlinked from goal.")

        link, created = GoalHabit.objects.get_or_create(goal=goal, habit=habit)
        return success_response(
            data=GoalHabitSerializer(link).data,
            message="Habit linked to goal." if created else "Habit already linked to goal.",
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ImportantEventViewSet(viewsets.ModelViewSet):
    """Manage student important dates and events excluded from daily habit streaks."""

    serializer_class = ImportantEventSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return ImportantEvent.objects.none()
        return ImportantEvent.objects.filter(user=self.request.user).select_related("goal")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ev = serializer.save(user=request.user)
        return success_response(
            data=self.get_serializer(ev).data,
            message="Important event saved.",
            status_code=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        ev = self.get_object()
        serializer = self.get_serializer(ev, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Event updated.")

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Event deleted.")


class TodoTaskViewSet(viewsets.ModelViewSet):
    """Manage quick to-do checklist tasks separate from daily habit streaks."""

    serializer_class = TodoTaskSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return TodoTask.objects.none()
        return TodoTask.objects.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = serializer.save(user=request.user)
        return success_response(
            data=self.get_serializer(task).data,
            message="To-do added.",
            status_code=status.HTTP_201_CREATED,
        )

    def partial_update(self, request, *args, **kwargs):
        task = self.get_object()
        serializer = self.get_serializer(task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="To-do updated.")

    @action(detail=True, methods=["post"])
    def toggle(self, request, pk=None):
        task = self.get_object()
        task.is_completed = not task.is_completed
        task.save(update_fields=["is_completed"])
        return success_response(data=self.get_serializer(task).data)

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="To-do deleted.")
