from datetime import date, timedelta

from django.core.cache import cache
from django.db.models import Sum

from apps.habits.models import Habit, HabitLog
from apps.habits.services import (
    calculate_habit_streaks,
    get_active_schedule_for_date,
    get_user_local_date,
    is_habit_scheduled_for_date,
)


def _user_cache_version(user_id) -> int:
    key = f"analytics_ver:{user_id}"
    ver = cache.get(key)
    if ver is None:
        cache.set(key, 1, timeout=86400)
        return 1
    return ver


def bump_user_analytics_cache(user_id) -> None:
    """Invalidate user analytics cache entries by bumping the user's version key."""
    key = f"analytics_ver:{user_id}"
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 2, timeout=86400)


def compute_period_habit_stats(user, start_date: date, end_date: date) -> dict:
    """Compute scheduled vs completed habit metrics over an inclusive local date window."""
    ver = _user_cache_version(user.id)
    cache_key = f"analytics:period:{user.id}:v{ver}:{start_date.isoformat()}:{end_date.isoformat()}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    habits = list(
        Habit.objects.filter(user=user)
        .exclude(status=Habit.Status.ARCHIVED)
        .select_related("category")
        .prefetch_related("schedules")
    )
    logs = HabitLog.objects.filter(user=user, log_date__gte=start_date, log_date__lte=end_date)
    log_status_map = {(log.habit_id, log.log_date): log.status for log in logs}

    scheduled_total = 0
    completed_total = 0
    missed_total = 0
    daily_breakdown = []
    best_day = None
    best_day_pct = -1.0

    cursor = start_date
    while cursor <= end_date:
        day_scheduled = 0
        day_completed = 0
        for habit in habits:
            sched = get_active_schedule_for_date(habit, cursor)
            if is_habit_scheduled_for_date(habit, cursor, schedule=sched, ignore_status=True):
                day_scheduled += 1
                if log_status_map.get((habit.id, cursor)) == HabitLog.Status.COMPLETED:
                    day_completed += 1
        scheduled_total += day_scheduled
        completed_total += day_completed
        missed_total += max(0, day_scheduled - day_completed)
        day_pct = round((day_completed / day_scheduled) * 100, 2) if day_scheduled else 0.0
        if day_scheduled > 0 and day_pct > best_day_pct:
            best_day_pct = day_pct
            best_day = cursor.isoformat()

        daily_breakdown.append(
            {
                "date": cursor.isoformat(),
                "scheduled": day_scheduled,
                "completed": day_completed,
                "completion_percentage": day_pct,
            }
        )
        cursor += timedelta(days=1)

    focus_seconds = 0
    if hasattr(user, "timer_sessions"):
        focus_seconds = (
            user.timer_sessions.filter(
                status="completed",
                started_at__date__gte=start_date,
                started_at__date__lte=end_date,
            ).aggregate(total=Sum("accumulated_seconds"))["total"]
            or 0
        )

    overall_pct = round((completed_total / scheduled_total) * 100, 2) if scheduled_total else 0.0
    result = {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "scheduled_habits": scheduled_total,
        "completed_habits": completed_total,
        "missed_habits": missed_total,
        "completion_percentage": overall_pct,
        "best_performing_day": best_day,
        "total_focus_seconds": focus_seconds,
        "daily_breakdown": daily_breakdown,
    }
    cache.set(cache_key, result, timeout=300)
    return result


def compute_habit_performance_list(user, start_date: date, end_date: date) -> list[dict]:
    """Return per-habit performance and streak metrics."""
    local_today = get_user_local_date(user)
    habits = (
        Habit.objects.filter(user=user)
        .exclude(status=Habit.Status.ARCHIVED)
        .select_related("category")
        .prefetch_related("schedules", "logs")
    )
    results = []
    for habit in habits:
        streaks = calculate_habit_streaks(habit, local_today)
        period_logs = [log for log in habit.logs.all() if start_date <= log.log_date <= end_date]
        completed_in_period = sum(1 for log in period_logs if log.status == HabitLog.Status.COMPLETED)
        results.append(
            {
                "habit_id": str(habit.id),
                "name": habit.name,
                "category": habit.category.name if habit.category else "Uncategorized",
                "tracking_type": habit.tracking_type,
                "completed_count": completed_in_period,
                **streaks,
            }
        )
    return results


def compute_category_performance(user, start_date: date, end_date: date) -> list[dict]:
    """Aggregate habit completions and focus time grouped by habit category."""
    habits = list(
        Habit.objects.filter(user=user)
        .exclude(status=Habit.Status.ARCHIVED)
        .select_related("category")
        .prefetch_related("schedules")
    )
    logs = HabitLog.objects.filter(
        user=user,
        log_date__gte=start_date,
        log_date__lte=end_date,
        status=HabitLog.Status.COMPLETED,
    )
    completed_pairs = {(log.habit_id, log.log_date) for log in logs}

    buckets: dict[str, dict] = {}
    for habit in habits:
        cat_name = habit.category.name if habit.category else "Uncategorized"
        cat_color = habit.category.color if habit.category else "#64748b"
        bucket = buckets.setdefault(
            cat_name,
            {
                "category": cat_name,
                "color": cat_color,
                "habits_count": 0,
                "scheduled": 0,
                "completed": 0,
                "focus_seconds": 0,
            },
        )
        bucket["habits_count"] += 1
        cursor = max(start_date, habit.start_date)
        end_bound = min(end_date, habit.end_date) if habit.end_date else end_date
        while cursor <= end_bound:
            sched = get_active_schedule_for_date(habit, cursor)
            if is_habit_scheduled_for_date(habit, cursor, schedule=sched, ignore_status=True):
                bucket["scheduled"] += 1
                if (habit.id, cursor) in completed_pairs:
                    bucket["completed"] += 1
            cursor += timedelta(days=1)

    if hasattr(user, "timer_sessions"):
        sessions = user.timer_sessions.filter(
            status="completed",
            habit__isnull=False,
            started_at__date__gte=start_date,
            started_at__date__lte=end_date,
        ).select_related("habit__category")
        for s in sessions:
            cat_name = s.habit.category.name if s.habit and s.habit.category else "Uncategorized"
            if cat_name in buckets:
                buckets[cat_name]["focus_seconds"] += s.accumulated_seconds

    output = []
    for item in buckets.values():
        pct = round((item["completed"] / item["scheduled"]) * 100, 2) if item["scheduled"] else 0.0
        output.append({**item, "completion_percentage": pct})
    return sorted(output, key=lambda r: r["completion_percentage"], reverse=True)
