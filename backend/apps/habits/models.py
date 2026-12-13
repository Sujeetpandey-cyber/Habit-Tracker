import uuid

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class HabitCategory(models.Model):
    """System-defined and user-defined habit categories."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="habit_categories",
    )
    name = models.CharField(max_length=80)
    color = models.CharField(max_length=24, blank=True, default="#6366f1")
    icon = models.CharField(max_length=32, blank=True, default="sparkles")
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "habit_categories"
        ordering = ["-is_system", "name"]

    def __str__(self) -> str:
        return self.name


class Habit(models.Model):
    """Core user habit definition."""

    class TrackingType(models.TextChoices):
        BOOLEAN = "boolean", "Boolean"
        NUMERIC = "numeric", "Numeric"
        DURATION = "duration", "Duration"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="habits",
    )
    category = models.ForeignKey(
        HabitCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="habits",
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    tracking_type = models.CharField(
        max_length=16,
        choices=TrackingType.choices,
        default=TrackingType.BOOLEAN,
    )
    target_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    unit = models.CharField(max_length=32, blank=True)
    priority = models.CharField(
        max_length=16,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    color = models.CharField(max_length=24, blank=True, default="#6366f1")
    icon = models.CharField(max_length=32, blank=True, default="check")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "habits"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"], name="habits_user_status_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.user_id})"


class HabitSchedule(models.Model):
    """Scheduling rule for a habit."""

    class FrequencyType(models.TextChoices):
        DAILY = "daily", "Daily"
        WEEKDAYS = "weekdays", "Specific Weekdays"
        WEEKLY_TARGET = "weekly_target", "Weekly Target"
        CUSTOM = "custom", "Custom"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    habit = models.ForeignKey(
        Habit,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    frequency_type = models.CharField(
        max_length=24,
        choices=FrequencyType.choices,
        default=FrequencyType.DAILY,
    )
    weekdays = models.JSONField(default=list, blank=True)
    weekly_target = models.PositiveSmallIntegerField(null=True, blank=True)
    custom_interval_days = models.PositiveSmallIntegerField(null=True, blank=True)
    reminder_time = models.TimeField(null=True, blank=True)
    effective_from = models.DateField()
    effective_until = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "habit_schedules"
        ordering = ["-effective_from"]

    def __str__(self) -> str:
        return f"{self.habit.name} - {self.frequency_type}"


class HabitLog(models.Model):
    """Daily completion record for a habit on a user-local calendar date."""

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partial"
        MISSED = "missed", "Missed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    habit = models.ForeignKey(
        Habit,
        on_delete=models.CASCADE,
        related_name="logs",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="habit_logs",
    )
    log_date = models.DateField()
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.COMPLETED,
    )
    actual_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "habit_logs"
        ordering = ["-log_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["habit", "log_date"],
                name="unique_habit_log_per_date",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "log_date"], name="habit_logs_user_date_idx"),
            models.Index(fields=["habit", "log_date"], name="habit_logs_habit_date_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.habit.name} @ {self.log_date}: {self.status}"


class SyncOperation(models.Model):
    """Idempotency log for offline queued habit mutations."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sync_operations",
    )
    operation_id = models.CharField(max_length=128)
    response_payload = models.JSONField(default=dict, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "sync_operations"
        constraints = [
            models.UniqueConstraint(fields=["user", "operation_id"], name="unique_user_sync_operation"),
        ]
