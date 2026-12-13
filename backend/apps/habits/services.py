from datetime import date, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Habit, HabitCategory, HabitLog, HabitSchedule


def get_user_local_date(user, now_utc=None) -> date:
    """Return the user's current local calendar date based on their IANA time zone."""
    tz_name = "UTC"
    profile = getattr(user, "profile", None)
    if profile and profile.timezone:
        tz_name = profile.timezone
    current = now_utc or timezone.now()
    return current.astimezone(ZoneInfo(tz_name)).date()


def get_active_schedule_for_date(habit: Habit, target_date: date) -> HabitSchedule | None:
    """Find the effective schedule for a habit on a given local date."""
    schedules = list(habit.schedules.all())
    for sched in schedules:
        if sched.effective_from <= target_date and (
            sched.effective_until is None or sched.effective_until >= target_date
        ):
            return sched
    return None


def is_habit_scheduled_for_date(
    habit: Habit,
    target_date: date,
    schedule: HabitSchedule | None = None,
    *,
    ignore_status: bool = False,
) -> bool:
    """Determine if a habit is scheduled for the given local calendar date."""
    if target_date < habit.start_date:
        return False
    if habit.end_date is not None and target_date > habit.end_date:
        return False
    if not ignore_status and habit.status != Habit.Status.ACTIVE:
        return False

    sched = schedule or get_active_schedule_for_date(habit, target_date)
    if sched is None:
        return True

    freq = sched.frequency_type
    if freq == HabitSchedule.FrequencyType.DAILY:
        return True
    if freq == HabitSchedule.FrequencyType.WEEKDAYS:
        return target_date.weekday() in (sched.weekdays or [])
    if freq == HabitSchedule.FrequencyType.WEEKLY_TARGET:
        if sched.weekdays:
            return target_date.weekday() in sched.weekdays
        return True
    if freq == HabitSchedule.FrequencyType.CUSTOM:
        if sched.custom_interval_days and sched.custom_interval_days > 0:
            return (target_date - sched.effective_from).days % sched.custom_interval_days == 0
        if sched.weekdays:
            return target_date.weekday() in sched.weekdays
        return True
    return True


def calculate_habit_streaks(habit: Habit, as_of_date: date, *, relief_days: int = 2) -> dict:
    """Calculate current streak, longest streak, and completion statistics with N-day relief."""
    end_bound = min(as_of_date, habit.end_date) if habit.end_date else as_of_date
    if end_bound < habit.start_date:
        return {
            "current_streak": 0,
            "longest_streak": 0,
            "total_completions": 0,
            "completion_rate": 0.0,
            "relief_days_used": 0,
            "relief_days_remaining": relief_days,
        }

    logs = list(habit.logs.filter(log_date__gte=habit.start_date, log_date__lte=end_bound))
    logs_by_date = {log.log_date: log.status for log in logs}
    total_completions = sum(1 for log in logs if log.status == HabitLog.Status.COMPLETED)

    latest_schedule = get_active_schedule_for_date(habit, end_bound)
    if (
        latest_schedule is not None
        and latest_schedule.frequency_type == HabitSchedule.FrequencyType.WEEKLY_TARGET
    ):
        weekly_target = latest_schedule.weekly_target or 1
        week_counts: dict[date, int] = {}
        for log in logs:
            if log.status == HabitLog.Status.COMPLETED:
                wk_start = log.log_date - timedelta(days=log.log_date.weekday())
                week_counts[wk_start] = week_counts.get(wk_start, 0) + 1

        first_week = habit.start_date - timedelta(days=habit.start_date.weekday())
        current_week = end_bound - timedelta(days=end_bound.weekday())
        running = 0
        longest = 0
        total_weeks = 0
        completed_weeks = 0
        wk = first_week
        while wk <= current_week:
            total_weeks += 1
            count = week_counts.get(wk, 0)
            if count >= weekly_target:
                running += 1
                completed_weeks += 1
                longest = max(longest, running)
            elif wk < current_week:
                running = 0
            wk += timedelta(days=7)

        rate = round((completed_weeks / total_weeks) * 100, 2) if total_weeks else 0.0
        return {
            "current_streak": running,
            "longest_streak": longest,
            "total_completions": total_completions,
            "completion_rate": rate,
            "relief_days_used": 0,
            "relief_days_remaining": relief_days,
        }

    running = 0
    longest = 0
    scheduled_count = 0
    completed_scheduled = 0
    consecutive_misses = 0

    cursor = habit.start_date
    while cursor <= end_bound:
        sched = get_active_schedule_for_date(habit, cursor)
        if is_habit_scheduled_for_date(habit, cursor, schedule=sched, ignore_status=True):
            scheduled_count += 1
            log_status = logs_by_date.get(cursor)
            if log_status == HabitLog.Status.COMPLETED:
                running += 1
                completed_scheduled += 1
                consecutive_misses = 0
                longest = max(longest, running)
            elif cursor == as_of_date and log_status is None:
                # Today is still open unless explicitly marked missed
                pass
            else:
                consecutive_misses += 1
                if consecutive_misses > relief_days:
                    running = 0
        cursor += timedelta(days=1)

    rate = round((completed_scheduled / scheduled_count) * 100, 2) if scheduled_count else 0.0
    used_relief = min(consecutive_misses, relief_days) if running > 0 else 0
    return {
        "current_streak": running,
        "longest_streak": longest,
        "total_completions": total_completions,
        "completion_rate": rate,
        "relief_days_used": used_relief,
        "relief_days_remaining": max(0, relief_days - used_relief),
    }


def compute_progress_percentage(habit: Habit, actual_value: Decimal | None) -> float:
    """Compute display progress percentage (capped at 100%)."""
    if habit.tracking_type == Habit.TrackingType.BOOLEAN:
        return 100.0 if (actual_value or Decimal("0")) > 0 else 0.0
    if not habit.target_value or habit.target_value <= 0 or actual_value is None:
        return 0.0
    pct = float((actual_value / habit.target_value) * Decimal("100"))
    return round(min(100.0, max(0.0, pct)), 2)


@transaction.atomic
def create_habit_with_schedule(*, user, habit_data: dict, schedule_data: dict | None = None) -> Habit:
    """Create a habit and its initial schedule inside a transaction."""
    category = habit_data.get("category")
    if category and not category.is_system and category.user_id != user.id:
        raise ValidationError({"category": ["You cannot use another user's category."]})

    habit = Habit.objects.create(user=user, **habit_data)
    sched_payload = dict(schedule_data or {})
    sched_payload.setdefault("frequency_type", HabitSchedule.FrequencyType.DAILY)
    sched_payload.setdefault("effective_from", habit.start_date)
    HabitSchedule.objects.create(habit=habit, **sched_payload)
    return habit


@transaction.atomic
def record_habit_log(
    *,
    user,
    habit: Habit,
    log_date: date | None = None,
    status_value: str | None = None,
    actual_value: Decimal | None = None,
    note: str = "",
    increment: bool = False,
) -> HabitLog:
    """Create or update a daily habit log entry with tracking-type validation."""
    if habit.user_id != user.id:
        raise ValidationError({"habit": ["Habit not found."]})
    if habit.status != Habit.Status.ACTIVE:
        raise ValidationError({"habit": [f"Cannot log progress for a {habit.status} habit."]})

    local_today = get_user_local_date(user)
    target_date = log_date or local_today

    if target_date > local_today:
        raise ValidationError({"log_date": ["Cannot record habit progress for a future date."]})
    if target_date < habit.start_date:
        raise ValidationError({"log_date": ["Date is before the habit start date."]})
    if habit.end_date is not None and target_date > habit.end_date:
        raise ValidationError({"log_date": ["Date is after the habit end date."]})

    existing = HabitLog.objects.select_for_update().filter(habit=habit, log_date=target_date).first()

    if habit.tracking_type == Habit.TrackingType.BOOLEAN:
        final_status = status_value or HabitLog.Status.COMPLETED
        if final_status not in (HabitLog.Status.COMPLETED, HabitLog.Status.MISSED):
            raise ValidationError({"status": ["Boolean habits accept 'completed' or 'missed'."]})
        final_value = Decimal("1") if final_status == HabitLog.Status.COMPLETED else Decimal("0")
    else:
        if actual_value is None:
            if status_value == HabitLog.Status.COMPLETED and habit.target_value is not None:
                actual_value = habit.target_value
            elif status_value == HabitLog.Status.MISSED:
                actual_value = Decimal("0")
            else:
                raise ValidationError({"actual_value": ["actual_value is required for numeric/duration habits."]})

        if actual_value < 0:
            raise ValidationError({"actual_value": ["actual_value must be non-negative."]})

        if increment and existing and existing.actual_value is not None:
            final_value = existing.actual_value + actual_value
        else:
            final_value = actual_value

        target = habit.target_value or Decimal("0")
        if final_value <= 0:
            final_status = HabitLog.Status.MISSED
        elif target > 0 and final_value >= target:
            final_status = HabitLog.Status.COMPLETED
        elif target > 0:
            final_status = HabitLog.Status.PARTIAL
        else:
            final_status = HabitLog.Status.COMPLETED

    log, _ = HabitLog.objects.update_or_create(
        habit=habit,
        log_date=target_date,
        defaults={
            "user": user,
            "status": final_status,
            "actual_value": final_value,
            "note": note,
        },
    )
    if final_status == HabitLog.Status.COMPLETED:
        from apps.gamification.services import handle_habit_completed_rewards

        streaks = calculate_habit_streaks(habit, local_today)
        handle_habit_completed_rewards(user=user, habit=habit, log_date=target_date, streaks=streaks)

    from apps.analytics.services import bump_user_analytics_cache

    bump_user_analytics_cache(user.id)
    return log
