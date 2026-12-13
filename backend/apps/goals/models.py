import uuid

from django.conf import settings
from django.db import models

from apps.habits.models import Habit


class Goal(models.Model):
    """Long-term user goal with selectable measurement method."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        PAUSED = "paused", "Paused"
        CANCELLED = "cancelled", "Cancelled"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class MeasurementMethod(models.TextChoices):
        NUMERIC_TARGET = "numeric_target", "Numeric Target"
        MILESTONES = "milestones", "Milestones"
        LINKED_HABITS = "linked_habits", "Linked Habits"
        MANUAL = "manual", "Manual"

    class GoalType(models.TextChoices):
        STANDARD = "standard", "Standard Goal"
        COMPETITIVE_EXAM = "competitive_exam", "Competitive Exam (Long Duration)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="goals",
    )
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=80, blank=True)
    goal_type = models.CharField(
        max_length=24,
        choices=GoalType.choices,
        default=GoalType.STANDARD,
    )
    streak_connected = models.BooleanField(default=True)
    priority = models.CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    measurement_method = models.CharField(
        max_length=24,
        choices=MeasurementMethod.choices,
        default=MeasurementMethod.MILESTONES,
    )
    start_date = models.DateField()
    deadline = models.DateField(null=True, blank=True)
    target_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    current_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "goals"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"], name="goals_user_status_idx"),
        ]

    def __str__(self) -> str:
        return self.name


class GoalMilestone(models.Model):
    """Milestone belonging to a goal."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="milestones")
    title = models.CharField(max_length=200)
    target_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "goal_milestones"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return self.title


class GoalHabit(models.Model):
    """Join table connecting goals and habits."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="goal_habits")
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name="habit_goals")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "goal_habits"
        constraints = [
            models.UniqueConstraint(fields=["goal", "habit"], name="unique_goal_habit_link"),
        ]


class ImportantEvent(models.Model):
    """Important student dates and events tracked separately from daily habit streaks."""

    class EventType(models.TextChoices):
        EXAM = "exam", "Exam"
        ASSIGNMENT = "assignment", "Assignment"
        DEADLINE = "deadline", "Deadline"
        EVENT = "event", "Event"
        OTHER = "other", "Other"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="important_events",
    )
    goal = models.ForeignKey(
        Goal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="important_events",
    )
    title = models.CharField(max_length=200)
    event_date = models.DateField()
    event_type = models.CharField(max_length=24, choices=EventType.choices, default=EventType.EVENT)
    description = models.TextField(blank=True)
    is_pinned = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "important_events"
        ordering = ["event_date", "-created_at"]


class TodoTask(models.Model):
    """Lightweight quick to-do items excluded from main habit streaks."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="todo_tasks",
    )
    title = models.CharField(max_length=200)
    due_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "todo_tasks"
        ordering = ["is_completed", "-created_at"]
