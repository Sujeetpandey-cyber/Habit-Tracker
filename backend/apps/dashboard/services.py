from calendar import monthrange
from datetime import date, timedelta

from django.db.models import Q, Sum

from apps.habits.models import Habit, HabitLog
from apps.habits.selectors import get_scheduled_habits_for_date
from apps.habits.serializers import HabitLogSerializer, HabitSerializer
from apps.habits.services import (
    calculate_habit_streaks,
    compute_progress_percentage,
    get_active_schedule_for_date,
    get_user_local_date,
    is_habit_scheduled_for_date,
)


def classify_focus_tier(focus_seconds: int) -> dict:
    """Classify focus hours into explicit dashboard color tiers (<5h, 5-10h, >10h)."""
    hours = round(focus_seconds / 3600, 2)
    if hours > 10:
        tier = "over_10h"
        label = "> 10 hrs (Deep Mastery)"
    elif hours >= 5:
        tier = "5_to_10h"
        label = "5–10 hrs (Strong Flow)"
    else:
        tier = "under_5h"
        label = "< 5 hrs (Warm-Up)"
    return {"tier": tier, "hours": hours, "label": label}


def resolve_date_range(local_today: date, range_name: str, start_str: str | None, end_str: str | None) -> tuple[date, date]:
    """Resolve dashboard filter range into inclusive (start_date, end_date)."""
    if range_name == "yesterday":
        y = local_today - timedelta(days=1)
        return y, y
    if range_name == "week":
        start = local_today - timedelta(days=local_today.weekday())
        return start, local_today
    if range_name == "month":
        return local_today.replace(day=1), local_today
    if range_name == "year":
        return local_today - timedelta(days=364), local_today
    if range_name == "custom" and start_str and end_str:
        start = date.fromisoformat(start_str)
        end = date.fromisoformat(end_str)
        return min(start, end), max(start, end)
    return local_today, local_today


def _build_heatmap_and_weekly_matrix(user, local_today: date) -> dict:
    """Build 365-day activity heatmap and Mon-Sun weekly habit completion matrix."""
    year_start = local_today - timedelta(days=364)
    habits = list(
        Habit.objects.filter(user=user)
        .exclude(status=Habit.Status.ARCHIVED)
        .select_related("category")
        .prefetch_related("schedules", "logs")
    )
    active_habits = [h for h in habits if h.status == Habit.Status.ACTIVE]

    completed_logs = HabitLog.objects.filter(
        user=user,
        log_date__gte=year_start,
        log_date__lte=local_today,
        status=HabitLog.Status.COMPLETED,
    )
    daily_counts: dict[date, int] = {}
    completed_pairs: set[tuple] = set()
    for log in completed_logs:
        daily_counts[log.log_date] = daily_counts.get(log.log_date, 0) + 1
        completed_pairs.add((log.habit_id, log.log_date))

    focus_by_day: dict[date, int] = {}
    if hasattr(user, "timer_sessions"):
        for s in user.timer_sessions.filter(status="completed", started_at__date__gte=year_start):
            if s.started_at:
                d = s.started_at.date()
                focus_by_day[d] = focus_by_day.get(d, 0) + s.accumulated_seconds

    heatmap_days = []
    for offset in range(365):
        d = year_start + timedelta(days=offset)
        tasks = daily_counts.get(d, 0)
        f_sec = focus_by_day.get(d, 0)
        if tasks == 0 and f_sec == 0:
            level = 0
        elif tasks == 1:
            level = 1
        elif tasks <= 3:
            level = 2
        elif tasks <= 5:
            level = 3
        else:
            level = 4
        heatmap_days.append(
            {
                "date": d.isoformat(),
                "weekday": d.weekday(),
                "tasks": tasks,
                "focus_seconds": f_sec,
                "level": level,
            }
        )

    # Weekly Mon-Sun matrix
    week_monday = local_today - timedelta(days=local_today.weekday())
    day_names = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    week_days = [
        {
            "date": (week_monday + timedelta(days=i)).isoformat(),
            "label": day_names[i],
            "day_number": (week_monday + timedelta(days=i)).day,
            "is_today": (week_monday + timedelta(days=i)) == local_today,
            "is_future": (week_monday + timedelta(days=i)) > local_today,
        }
        for i in range(7)
    ]

    habit_rows = []
    for habit in active_habits:
        streaks = calculate_habit_streaks(habit, local_today)
        cells = []
        week_done = 0
        week_sched = 0
        for i in range(7):
            d = week_monday + timedelta(days=i)
            sched = get_active_schedule_for_date(habit, d)
            is_sched = is_habit_scheduled_for_date(habit, d, schedule=sched)
            is_done = (habit.id, d) in completed_pairs
            if is_sched:
                week_sched += 1
            if is_done:
                week_done += 1
            cells.append(
                {
                    "date": d.isoformat(),
                    "scheduled": is_sched,
                    "completed": is_done,
                    "is_future": d > local_today,
                }
            )
        habit_rows.append(
            {
                "id": str(habit.id),
                "name": habit.name,
                "color": habit.color,
                "icon": habit.icon,
                "tracking_type": habit.tracking_type,
                "current_streak": streaks["current_streak"],
                "relief_days_remaining": streaks["relief_days_remaining"],
                "week_completed": week_done,
                "week_scheduled": week_sched,
                "cells": cells,
            }
        )

    total_tasks = HabitLog.objects.filter(user=user, status=HabitLog.Status.COMPLETED).count()
    rates = [calculate_habit_streaks(h, local_today)["completion_rate"] for h in active_habits]
    consistency_rate = round(sum(rates) / len(rates), 1) if rates else 0.0

    return {
        "year": local_today.year,
        "consistency_rate": consistency_rate,
        "total_tasks": total_tasks,
        "heatmap_days": heatmap_days,
        "week_days": week_days,
        "habit_rows": habit_rows,
    }


def build_dashboard_summary(
    user,
    *,
    range_name: str = "today",
    start_str: str | None = None,
    end_str: str | None = None,
    serializer_context: dict | None = None,
) -> dict:
    """Aggregate daily or filtered dashboard metrics for the authenticated user."""
    local_today = get_user_local_date(user)
    start_date, end_date = resolve_date_range(local_today, range_name, start_str, end_str)
    target_date = end_date if start_date == end_date else local_today

    scheduled = get_scheduled_habits_for_date(user, target_date)
    boolean_total = 0
    boolean_completed = 0
    numeric_duration_progress = []
    completed_items = []
    pending_items = []
    upcoming_reminders = []
    best_streak = 0
    min_relief_remaining = 2

    for habit, log in scheduled:
        streaks = calculate_habit_streaks(habit, target_date)
        best_streak = max(best_streak, streaks["current_streak"])
        min_relief_remaining = min(min_relief_remaining, streaks["relief_days_remaining"])
        sched = get_active_schedule_for_date(habit, target_date)
        if sched and sched.reminder_time:
            upcoming_reminders.append(
                {
                    "habit_id": str(habit.id),
                    "habit_name": habit.name,
                    "reminder_time": sched.reminder_time.strftime("%H:%M"),
                }
            )

        habit_data = HabitSerializer(habit, context=serializer_context or {}).data
        log_data = HabitLogSerializer(log).data if log else None
        entry = {"habit": habit_data, "log": log_data}

        is_done = log is not None and log.status == HabitLog.Status.COMPLETED
        if is_done:
            completed_items.append(entry)
        else:
            pending_items.append(entry)

        if habit.tracking_type == Habit.TrackingType.BOOLEAN:
            boolean_total += 1
            if is_done:
                boolean_completed += 1
        else:
            actual = log.actual_value if log else None
            numeric_duration_progress.append(
                {
                    "habit_id": str(habit.id),
                    "name": habit.name,
                    "tracking_type": habit.tracking_type,
                    "target_value": str(habit.target_value) if habit.target_value is not None else None,
                    "actual_value": str(actual) if actual is not None else "0",
                    "unit": habit.unit,
                    "progress_percentage": compute_progress_percentage(habit, actual),
                }
            )

    boolean_pct = round((boolean_completed / boolean_total) * 100, 2) if boolean_total > 0 else 0.0

    recent_logs = (
        HabitLog.objects.filter(user=user, log_date__gte=start_date, log_date__lte=end_date)
        .select_related("habit")
        .order_by("-updated_at")[:10]
    )
    recent_activities = [
        {
            "id": str(item.id),
            "habit_id": str(item.habit_id),
            "habit_name": item.habit.name,
            "log_date": item.log_date.isoformat(),
            "status": item.status,
            "actual_value": str(item.actual_value) if item.actual_value is not None else None,
            "updated_at": item.updated_at.isoformat(),
        }
        for item in recent_logs
    ]

    active_goals_count = 0
    upcoming_events = []
    if hasattr(user, "goals"):
        active_goals_count = user.goals.filter(status="active").count()
    if hasattr(user, "important_events"):
        for ev in user.important_events.filter(event_date__gte=local_today).order_by("event_date")[:5]:
            upcoming_events.append(
                {
                    "id": str(ev.id),
                    "title": ev.title,
                    "event_date": ev.event_date.isoformat(),
                    "event_type": ev.event_type,
                    "days_remaining": (ev.event_date - local_today).days,
                }
            )

    focus_time_seconds = 0
    if hasattr(user, "timer_sessions"):
        focus_time_seconds = (
            user.timer_sessions.filter(
                status="completed",
                started_at__date__gte=start_date,
                started_at__date__lte=end_date,
            ).aggregate(total=Sum("accumulated_seconds"))["total"]
            or 0
        )

    matrix_and_heatmap = _build_heatmap_and_weekly_matrix(user, local_today)
    display_name = f"{user.first_name} {user.last_name}".strip() or user.email
    return {
        "welcome_name": display_name,
        "date": target_date.isoformat(),
        "range": range_name,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily_progress": {
            "boolean_total_scheduled": boolean_total,
            "boolean_completed": boolean_completed,
            "boolean_completion_percentage": boolean_pct,
            "numeric_duration_progress": numeric_duration_progress,
        },
        "active_habits_count": Habit.objects.filter(user=user, status=Habit.Status.ACTIVE).count(),
        "completed_habits": completed_items,
        "pending_habits": pending_items,
        "current_best_streak": best_streak,
        "relief_days_remaining": min_relief_remaining,
        "active_goals_count": active_goals_count,
        "upcoming_events": upcoming_events,
        "focus_time_seconds": focus_time_seconds,
        "focus_tier": classify_focus_tier(focus_time_seconds),
        "upcoming_reminders": sorted(upcoming_reminders, key=lambda r: r["reminder_time"]),
        "recent_activities": recent_activities,
        **matrix_and_heatmap,
    }


def build_calendar_grid(user, *, year: int, month: int, habit_id: str | None = None) -> list[dict]:
    """Build day-by-day completion color indicators (green/yellow/red/grey) for a month."""
    local_today = get_user_local_date(user)
    days_in_month = monthrange(year, month)[1]
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    habits_qs = (
        Habit.objects.filter(user=user)
        .exclude(status=Habit.Status.ARCHIVED)
        .filter(start_date__lte=end_date)
        .filter(Q(end_date__isnull=True) | Q(end_date__gte=start_date))
        .prefetch_related("schedules")
    )
    if habit_id:
        habits_qs = habits_qs.filter(id=habit_id)
    habits = list(habits_qs)

    logs = HabitLog.objects.filter(
        user=user,
        habit__in=habits,
        log_date__gte=start_date,
        log_date__lte=end_date,
    )
    log_map = {(log.habit_id, log.log_date): log.status for log in logs}

    event_counts: dict[date, int] = {}
    if hasattr(user, "important_events"):
        for ev in user.important_events.filter(event_date__gte=start_date, event_date__lte=end_date):
            event_counts[ev.event_date] = event_counts.get(ev.event_date, 0) + 1

    days = []
    for day_num in range(1, days_in_month + 1):
        current = date(year, month, day_num)
        scheduled_habits = [
            h
            for h in habits
            if is_habit_scheduled_for_date(
                h,
                current,
                schedule=get_active_schedule_for_date(h, current),
                ignore_status=True,
            )
        ]
        scheduled_count = len(scheduled_habits)
        if scheduled_count == 0 or current > local_today:
            color = "grey"
            completed_count = 0
        else:
            completed_count = sum(
                1 for h in scheduled_habits if log_map.get((h.id, current)) == HabitLog.Status.COMPLETED
            )
            partial_count = sum(
                1 for h in scheduled_habits if log_map.get((h.id, current)) == HabitLog.Status.PARTIAL
            )
            if completed_count == scheduled_count:
                color = "green"
            elif completed_count > 0 or partial_count > 0:
                color = "yellow"
            elif current == local_today:
                has_explicit_miss = any(
                    log_map.get((h.id, current)) == HabitLog.Status.MISSED for h in scheduled_habits
                )
                color = "red" if has_explicit_miss else "grey"
            else:
                color = "red"

        days.append(
            {
                "date": current.isoformat(),
                "color": color,
                "scheduled_count": scheduled_count,
                "completed_count": completed_count,
                "has_event": event_counts.get(current, 0) > 0,
                "event_count": event_counts.get(current, 0),
            }
        )
    return days
