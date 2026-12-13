from datetime import date

from django.db.models import Q, QuerySet

from .models import Habit, HabitCategory, HabitLog
from .services import get_active_schedule_for_date, get_user_local_date, is_habit_scheduled_for_date


def get_user_categories(user) -> QuerySet[HabitCategory]:
    """Return system categories and categories created by the given user."""
    return HabitCategory.objects.filter(Q(is_system=True) | Q(user=user))


def get_user_habits(user, *, status_filter: str | None = None) -> QuerySet[Habit]:
    """Return habits owned by the given user with related category and schedules."""
    qs = (
        Habit.objects.filter(user=user)
        .select_related("category")
        .prefetch_related("schedules")
    )
    if status_filter:
        qs = qs.filter(status=status_filter)
    return qs


def get_scheduled_habits_for_date(user, target_date: date | None = None) -> list[tuple[Habit, HabitLog | None]]:
    """Return active habits scheduled on target_date along with that date's log if present."""
    local_date = target_date or get_user_local_date(user)
    habits = list(
        Habit.objects.filter(user=user, status=Habit.Status.ACTIVE, start_date__lte=local_date)
        .filter(Q(end_date__isnull=True) | Q(end_date__gte=local_date))
        .select_related("category")
        .prefetch_related("schedules")
    )
    logs_by_habit_id = {
        log.habit_id: log
        for log in HabitLog.objects.filter(user=user, log_date=local_date, habit__in=habits)
    }

    scheduled: list[tuple[Habit, HabitLog | None]] = []
    for habit in habits:
        sched = get_active_schedule_for_date(habit, local_date)
        if is_habit_scheduled_for_date(habit, local_date, schedule=sched):
            scheduled.append((habit, logs_by_habit_id.get(habit.id)))
    return scheduled
