from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum

from apps.habits.models import HabitLog
from apps.habits.services import get_active_schedule_for_date, get_user_local_date, is_habit_scheduled_for_date
from .models import Goal, GoalMilestone


def compute_goal_progress_percentage(goal: Goal, user=None) -> float:
    """Compute goal completion percentage using the goal's selected measurement method."""
    method = goal.measurement_method

    if method == Goal.MeasurementMethod.NUMERIC_TARGET:
        if not goal.target_value or goal.target_value <= 0:
            return 0.0
        pct = float((goal.current_value / goal.target_value) * Decimal("100"))
        return round(min(100.0, max(0.0, pct)), 2)

    if method == Goal.MeasurementMethod.MILESTONES:
        milestones = list(goal.milestones.all())
        if not milestones:
            return 0.0
        done = sum(1 for m in milestones if m.status == GoalMilestone.Status.COMPLETED)
        return round((done / len(milestones)) * 100, 2)

    if method == Goal.MeasurementMethod.LINKED_HABITS:
        links = list(goal.goal_habits.select_related("habit").prefetch_related("habit__schedules"))
        if not links:
            return 0.0
        today = get_user_local_date(user or goal.user)
        end_bound = min(today, goal.deadline) if goal.deadline else today
        if end_bound < goal.start_date:
            return 0.0

        habits = [link.habit for link in links]
        logs = HabitLog.objects.filter(
            habit__in=habits,
            log_date__gte=goal.start_date,
            log_date__lte=end_bound,
            status=HabitLog.Status.COMPLETED,
        )
        completed_pairs = {(log.habit_id, log.log_date) for log in logs}

        scheduled_total = 0
        completed_total = 0
        for habit in habits:
            cursor = max(goal.start_date, habit.start_date)
            h_end = min(end_bound, habit.end_date) if habit.end_date else end_bound
            while cursor <= h_end:
                sched = get_active_schedule_for_date(habit, cursor)
                if is_habit_scheduled_for_date(habit, cursor, schedule=sched, ignore_status=True):
                    scheduled_total += 1
                    if (habit.id, cursor) in completed_pairs:
                        completed_total += 1
                cursor += timedelta(days=1)

        return round((completed_total / scheduled_total) * 100, 2) if scheduled_total else 0.0

    return round(min(100.0, max(0.0, float(goal.current_value or 0))), 2)


def compute_goal_tracking_info(goal: Goal, user=None, *, relief_days: int = 2) -> dict:
    """Compute either streak-connected tracking or separate long-duration competitive exam metrics."""
    owner = user or goal.user
    today = get_user_local_date(owner)

    focus_seconds = 0
    if hasattr(goal, "timer_sessions"):
        focus_seconds = (
            goal.timer_sessions.filter(status="completed").aggregate(total=Sum("accumulated_seconds"))["total"]
            or 0
        )
    focus_hours = round(focus_seconds / 3600, 2)

    if goal.goal_type == Goal.GoalType.COMPETITIVE_EXAM:
        total_days = ((goal.deadline - goal.start_date).days + 1) if goal.deadline else 0
        elapsed_days = max(0, (min(today, goal.deadline or today) - goal.start_date).days + 1)
        days_remaining = max(0, (goal.deadline - today).days) if goal.deadline else None
        timeline_pct = round((elapsed_days / total_days) * 100, 1) if total_days > 0 else 0.0
        return {
            "is_competitive_exam": True,
            "streak_connected": False,
            "current_streak": 0,
            "longest_streak": 0,
            "focus_hours": focus_hours,
            "total_days": total_days,
            "elapsed_days": elapsed_days,
            "days_remaining": days_remaining,
            "timeline_percentage": min(100.0, timeline_pct),
        }

    # Standard goal connected to streak
    end_bound = min(today, goal.deadline) if goal.deadline else today
    if end_bound < goal.start_date or not goal.streak_connected:
        return {
            "is_competitive_exam": False,
            "streak_connected": goal.streak_connected,
            "current_streak": 0,
            "longest_streak": 0,
            "focus_hours": focus_hours,
        }

    links = list(goal.goal_habits.select_related("habit").prefetch_related("habit__schedules"))
    habits = [link.habit for link in links]

    active_dates: set = set()
    if habits:
        for log in HabitLog.objects.filter(
            habit__in=habits,
            log_date__gte=goal.start_date,
            log_date__lte=end_bound,
            status=HabitLog.Status.COMPLETED,
        ):
            active_dates.add(log.log_date)
    for m in goal.milestones.all():
        if m.completed_at:
            active_dates.add(m.completed_at.date())
    if hasattr(goal, "timer_sessions"):
        for s in goal.timer_sessions.filter(status="completed", started_at__isnull=False):
            active_dates.add(s.started_at.date())

    running = 0
    longest = 0
    consecutive_misses = 0
    cursor = goal.start_date
    while cursor <= end_bound:
        if cursor in active_dates:
            running += 1
            consecutive_misses = 0
            longest = max(longest, running)
        elif cursor == today:
            pass
        else:
            consecutive_misses += 1
            if consecutive_misses > relief_days:
                running = 0
        cursor += timedelta(days=1)

    return {
        "is_competitive_exam": False,
        "streak_connected": True,
        "current_streak": running,
        "longest_streak": longest,
        "focus_hours": focus_hours,
    }
