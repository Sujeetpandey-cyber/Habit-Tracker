from rest_framework import serializers

from .models import Habit, HabitCategory, HabitLog, HabitSchedule
from .services import calculate_habit_streaks, compute_progress_percentage, get_user_local_date


class HabitCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitCategory
        fields = ["id", "name", "color", "icon", "is_system", "created_at"]
        read_only_fields = ["id", "is_system", "created_at"]


class HabitScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitSchedule
        fields = [
            "id",
            "frequency_type",
            "weekdays",
            "weekly_target",
            "custom_interval_days",
            "reminder_time",
            "effective_from",
            "effective_until",
        ]
        read_only_fields = ["id"]

    def validate_weekdays(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("weekdays must be a list of integers 0..6.")
        for day in value:
            if not isinstance(day, int) or day < 0 or day > 6:
                raise serializers.ValidationError("Each weekday must be an integer between 0 (Mon) and 6 (Sun).")
        return sorted(set(value))

    def validate(self, attrs):
        freq = attrs.get("frequency_type", HabitSchedule.FrequencyType.DAILY)
        weekdays = attrs.get("weekdays", [])
        weekly_target = attrs.get("weekly_target")
        if freq == HabitSchedule.FrequencyType.WEEKDAYS and not weekdays:
            raise serializers.ValidationError({"weekdays": ["Select at least one weekday."]})
        if freq == HabitSchedule.FrequencyType.WEEKLY_TARGET and (not weekly_target or weekly_target < 1 or weekly_target > 7):
            raise serializers.ValidationError({"weekly_target": ["weekly_target must be between 1 and 7."]})
        return attrs


class HabitLogSerializer(serializers.ModelSerializer):
    progress_percentage = serializers.SerializerMethodField()

    class Meta:
        model = HabitLog
        fields = [
            "id",
            "habit",
            "log_date",
            "status",
            "actual_value",
            "progress_percentage",
            "note",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "habit", "created_at", "updated_at"]

    def get_progress_percentage(self, obj: HabitLog) -> float:
        return compute_progress_percentage(obj.habit, obj.actual_value)


class HabitLogInputSerializer(serializers.Serializer):
    log_date = serializers.DateField(required=False)
    status = serializers.ChoiceField(choices=HabitLog.Status.choices, required=False)
    actual_value = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    note = serializers.CharField(required=False, allow_blank=True, default="")
    increment = serializers.BooleanField(required=False, default=False)


class HabitSerializer(serializers.ModelSerializer):
    category_detail = HabitCategorySerializer(source="category", read_only=True)
    schedules = HabitScheduleSerializer(many=True, read_only=True)
    schedule = HabitScheduleSerializer(write_only=True, required=False)
    streaks = serializers.SerializerMethodField()

    class Meta:
        model = Habit
        fields = [
            "id",
            "category",
            "category_detail",
            "name",
            "description",
            "tracking_type",
            "target_value",
            "unit",
            "priority",
            "start_date",
            "end_date",
            "status",
            "color",
            "icon",
            "schedules",
            "schedule",
            "streaks",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "status", "created_at", "updated_at"]

    def validate(self, attrs):
        tracking_type = attrs.get("tracking_type", getattr(self.instance, "tracking_type", Habit.TrackingType.BOOLEAN))
        target_value = attrs.get("target_value", getattr(self.instance, "target_value", None))
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))

        if tracking_type in (Habit.TrackingType.NUMERIC, Habit.TrackingType.DURATION):
            if target_value is None or target_value <= 0:
                raise serializers.ValidationError({"target_value": ["A positive target_value is required for numeric/duration habits."]})
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({"end_date": ["end_date cannot be earlier than start_date."]})
        return attrs

    def get_streaks(self, obj: Habit) -> dict:
        request = self.context.get("request")
        as_of = get_user_local_date(request.user) if request and request.user.is_authenticated else obj.start_date
        return calculate_habit_streaks(obj, as_of)


class TodayHabitSerializer(serializers.Serializer):
    habit = HabitSerializer()
    today_log = HabitLogSerializer(allow_null=True)
