import uuid

from django.conf import settings
from django.db import models

from apps.goals.models import Goal
from apps.habits.models import Habit


class TimerSession(models.Model):
    """Server-authoritative timer session supporting Pomodoro, Stopwatch, and Countdown."""

    class TimerType(models.TextChoices):
        POMODORO = "pomodoro", "Pomodoro"
        STOPWATCH = "stopwatch", "Stopwatch"
        COUNTDOWN = "countdown", "Countdown"

    class PomodoroPhase(models.TextChoices):
        FOCUS = "focus", "Focus"
        SHORT_BREAK = "short_break", "Short Break"
        LONG_BREAK = "long_break", "Long Break"

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        PAUSED = "paused", "Paused"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="timer_sessions",
    )
    habit = models.ForeignKey(
        Habit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="timer_sessions",
    )
    goal = models.ForeignKey(
        Goal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="timer_sessions",
    )
    timer_type = models.CharField(max_length=16, choices=TimerType.choices)
    pomodoro_phase = models.CharField(
        max_length=16,
        choices=PomodoroPhase.choices,
        blank=True,
        default="",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.RUNNING,
    )
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    accumulated_seconds = models.PositiveIntegerField(default=0)
    current_segment_started_at = models.DateTimeField(null=True, blank=True)
    planned_duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    laps = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "timer_sessions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "created_at"], name="timer_sess_user_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.timer_type} ({self.status}) - {self.user_id}"


class TimerPreset(models.Model):
    """Saved user timer presets."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="timer_presets",
    )
    name = models.CharField(max_length=100)
    timer_type = models.CharField(max_length=16, choices=TimerSession.TimerType.choices)
    focus_seconds = models.PositiveIntegerField(null=True, blank=True)
    short_break_seconds = models.PositiveIntegerField(null=True, blank=True)
    long_break_seconds = models.PositiveIntegerField(null=True, blank=True)
    long_break_interval = models.PositiveSmallIntegerField(default=4)
    countdown_seconds = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "timer_presets"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
