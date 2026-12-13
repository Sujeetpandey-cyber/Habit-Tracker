from datetime import timedelta
from zoneinfo import ZoneInfo

from celery import shared_task
from django.utils import timezone

from apps.goals.models import Goal
from apps.habits.models import Habit
from apps.habits.services import get_active_schedule_for_date, is_habit_scheduled_for_date
from apps.timer.services import recover_abandoned_sessions
from .models import Notification
from .services import create_notification_idempotent, dispatch_pending_notifications


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def dispatch_due_notifications_task(self):
    """Deliver all due pending notifications."""
    return dispatch_pending_notifications()


@shared_task
def schedule_habit_reminders_task():
    """Enqueue due habit reminders matching each user's local HH:MM window."""
    now_utc = timezone.now()
    habits = (
        Habit.objects.filter(status=Habit.Status.ACTIVE)
        .select_related("user", "user__profile")
        .prefetch_related("schedules")
    )
    created = 0
    for habit in habits:
        tz_name = getattr(getattr(habit.user, "profile", None), "timezone", "UTC") or "UTC"
        local_dt = now_utc.astimezone(ZoneInfo(tz_name))
        local_date = local_dt.date()
        sched = get_active_schedule_for_date(habit, local_date)
        if not sched or not sched.reminder_time:
            continue
        if not is_habit_scheduled_for_date(habit, local_date, schedule=sched):
            continue
        if sched.reminder_time.hour == local_dt.hour and abs(sched.reminder_time.minute - local_dt.minute) <= 4:
            notif = create_notification_idempotent(
                user=habit.user,
                title=f"Reminder: {habit.name}",
                message=f"Time for your scheduled habit '{habit.name}'.",
                notification_type="habit_reminder",
                scheduled_at=now_utc,
                dedup_key=f"habit:{habit.id}:{local_date.isoformat()}",
            )
            if notif:
                created += 1
    return created


@shared_task
def schedule_goal_deadline_reminders_task():
    """Notify users about active goals with deadlines within the next 2 days."""
    now_utc = timezone.now()
    today = now_utc.date()
    upcoming = Goal.objects.filter(
        status=Goal.Status.ACTIVE,
        deadline__gte=today,
        deadline__lte=today + timedelta(days=2),
    ).select_related("user")
    created = 0
    for goal in upcoming:
        notif = create_notification_idempotent(
            user=goal.user,
            title=f"Upcoming Goal Deadline: {goal.name}",
            message=f"Your goal '{goal.name}' is due on {goal.deadline.isoformat()}.",
            notification_type="goal_deadline",
            scheduled_at=now_utc,
            dedup_key=f"goal:{goal.id}:{today.isoformat()}",
        )
        if notif:
            created += 1
    return created


@shared_task
def cleanup_old_notifications_and_sessions_task(days: int = 90):
    """Remove old read notifications and pause abandoned running timer sessions."""
    cutoff = timezone.now() - timedelta(days=days)
    deleted, _ = Notification.objects.filter(
        status=Notification.Status.READ,
        read_at__lt=cutoff,
    ).delete()
    recovered = recover_abandoned_sessions(max_age_hours=24)
    return {"deleted_notifications": deleted, "recovered_sessions": recovered}
