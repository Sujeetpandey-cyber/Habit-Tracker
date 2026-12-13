from rest_framework import serializers

from .models import TimerPreset, TimerSession
from .services import compute_elapsed_seconds


class TimerSessionSerializer(serializers.ModelSerializer):
    elapsed_seconds = serializers.SerializerMethodField()
    habit_name = serializers.CharField(source="habit.name", read_only=True, default=None)
    goal_name = serializers.CharField(source="goal.name", read_only=True, default=None)

    class Meta:
        model = TimerSession
        fields = [
            "id",
            "habit",
            "habit_name",
            "goal",
            "goal_name",
            "timer_type",
            "pomodoro_phase",
            "status",
            "started_at",
            "ended_at",
            "accumulated_seconds",
            "current_segment_started_at",
            "planned_duration_seconds",
            "elapsed_seconds",
            "laps",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "started_at",
            "ended_at",
            "accumulated_seconds",
            "current_segment_started_at",
            "laps",
            "created_at",
            "updated_at",
        ]

    def get_elapsed_seconds(self, obj: TimerSession) -> int:
        return compute_elapsed_seconds(obj)


class CreateTimerSessionSerializer(serializers.Serializer):
    timer_type = serializers.ChoiceField(choices=TimerSession.TimerType.choices)
    habit_id = serializers.UUIDField(required=False, allow_null=True)
    goal_id = serializers.UUIDField(required=False, allow_null=True)
    pomodoro_phase = serializers.ChoiceField(
        choices=TimerSession.PomodoroPhase.choices,
        required=False,
        default="",
        allow_blank=True,
    )
    planned_duration_seconds = serializers.IntegerField(required=False, allow_null=True, min_value=1)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class TimerPresetSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimerPreset
        fields = [
            "id",
            "name",
            "timer_type",
            "focus_seconds",
            "short_break_seconds",
            "long_break_seconds",
            "long_break_interval",
            "countdown_seconds",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]
