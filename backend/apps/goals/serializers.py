from rest_framework import serializers

from apps.habits.services import get_user_local_date
from .models import Goal, GoalHabit, GoalMilestone, ImportantEvent, TodoTask
from .services import compute_goal_progress_percentage, compute_goal_tracking_info


class GoalMilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoalMilestone
        fields = ["id", "goal", "title", "target_date", "completed_at", "status", "created_at"]
        read_only_fields = ["id", "goal", "completed_at", "created_at"]


class GoalHabitSerializer(serializers.ModelSerializer):
    habit_name = serializers.CharField(source="habit.name", read_only=True)

    class Meta:
        model = GoalHabit
        fields = ["id", "goal", "habit", "habit_name", "created_at"]
        read_only_fields = ["id", "goal", "created_at"]


class GoalSerializer(serializers.ModelSerializer):
    milestones = GoalMilestoneSerializer(many=True, read_only=True)
    linked_habits = GoalHabitSerializer(source="goal_habits", many=True, read_only=True)
    progress_percentage = serializers.SerializerMethodField()
    tracking_info = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = [
            "id",
            "name",
            "description",
            "category",
            "goal_type",
            "streak_connected",
            "priority",
            "measurement_method",
            "start_date",
            "deadline",
            "target_value",
            "current_value",
            "status",
            "progress_percentage",
            "tracking_info",
            "milestones",
            "linked_habits",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        method = attrs.get(
            "measurement_method",
            getattr(self.instance, "measurement_method", Goal.MeasurementMethod.MILESTONES),
        )
        goal_type = attrs.get(
            "goal_type",
            getattr(self.instance, "goal_type", Goal.GoalType.STANDARD),
        )
        target_value = attrs.get("target_value", getattr(self.instance, "target_value", None))
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        deadline = attrs.get("deadline", getattr(self.instance, "deadline", None))

        if method == Goal.MeasurementMethod.NUMERIC_TARGET and (target_value is None or target_value <= 0):
            raise serializers.ValidationError({"target_value": ["Numeric goals require a positive target_value."]})
        if start_date and deadline and deadline < start_date:
            raise serializers.ValidationError({"deadline": ["End date cannot precede start_date."]})
        if goal_type == Goal.GoalType.COMPETITIVE_EXAM:
            attrs["streak_connected"] = False
        return attrs

    def get_progress_percentage(self, obj: Goal) -> float:
        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else obj.user
        return compute_goal_progress_percentage(obj, user=user)

    def get_tracking_info(self, obj: Goal) -> dict:
        request = self.context.get("request")
        user = request.user if request and request.user.is_authenticated else obj.user
        return compute_goal_tracking_info(obj, user=user)


class ImportantEventSerializer(serializers.ModelSerializer):
    days_remaining = serializers.SerializerMethodField()
    goal_name = serializers.CharField(source="goal.name", read_only=True, default=None)

    class Meta:
        model = ImportantEvent
        fields = [
            "id",
            "goal",
            "goal_name",
            "title",
            "event_date",
            "event_type",
            "description",
            "is_pinned",
            "days_remaining",
            "created_at",
        ]
        read_only_fields = ["id", "days_remaining", "created_at"]

    def get_days_remaining(self, obj: ImportantEvent) -> int:
        request = self.context.get("request")
        today = get_user_local_date(request.user) if request and request.user.is_authenticated else obj.event_date
        return (obj.event_date - today).days


class TodoTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = TodoTask
        fields = ["id", "title", "due_date", "is_completed", "created_at"]
        read_only_fields = ["id", "created_at"]
