from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.goals.models import Goal
from apps.habits.models import Habit
from apps.habits.services import record_habit_log
from .models import TimerSession

DEFAULT_POMODORO_DURATIONS = {
    TimerSession.PomodoroPhase.FOCUS: 25 * 60,
    TimerSession.PomodoroPhase.SHORT_BREAK: 5 * 60,
    TimerSession.PomodoroPhase.LONG_BREAK: 15 * 60,
}


def compute_elapsed_seconds(session: TimerSession, now_utc=None) -> int:
    """Calculate total active elapsed seconds using UTC timestamps."""
    total = session.accumulated_seconds
    if session.status == TimerSession.Status.RUNNING and session.current_segment_started_at:
        current = now_utc or timezone.now()
        delta = int((current - session.current_segment_started_at).total_seconds())
        total += max(0, delta)
    return total


@transaction.atomic
def start_timer_session(
    *,
    user,
    timer_type: str,
    habit: Habit | None = None,
    goal: Goal | None = None,
    planned_duration_seconds: int | None = None,
    pomodoro_phase: str = "",
    notes: str = "",
    now_utc=None,
) -> TimerSession:
    """Start a new timer session while enforcing single active session per user."""
    if habit and habit.user_id != user.id:
        raise ValidationError({"habit": ["Habit not found."]})
    if goal and goal.user_id != user.id:
        raise ValidationError({"goal": ["Goal not found."]})

    active = (
        TimerSession.objects.select_for_update()
        .filter(user=user, status__in=[TimerSession.Status.RUNNING, TimerSession.Status.PAUSED])
        .first()
    )
    if active:
        raise ValidationError(
            {"active_session": [f"An active timer session ({active.id}) is already in progress."]}
        )

    if timer_type == TimerSession.TimerType.POMODORO:
        phase = pomodoro_phase or TimerSession.PomodoroPhase.FOCUS
        planned = planned_duration_seconds or DEFAULT_POMODORO_DURATIONS.get(phase, 1500)
    elif timer_type == TimerSession.TimerType.COUNTDOWN:
        phase = ""
        if not planned_duration_seconds or planned_duration_seconds <= 0:
            raise ValidationError(
                {"planned_duration_seconds": ["Countdown timer requires a positive duration in seconds."]}
            )
        planned = planned_duration_seconds
    else:
        phase = ""
        planned = planned_duration_seconds

    now = now_utc or timezone.now()
    return TimerSession.objects.create(
        user=user,
        habit=habit,
        goal=goal,
        timer_type=timer_type,
        pomodoro_phase=phase,
        status=TimerSession.Status.RUNNING,
        started_at=now,
        current_segment_started_at=now,
        planned_duration_seconds=planned,
        notes=notes,
    )


@transaction.atomic
def pause_timer_session(session_id, user, now_utc=None) -> TimerSession:
    """Pause a running session idempotently, folding elapsed active segment into accumulated_seconds."""
    session = TimerSession.objects.select_for_update().get(pk=session_id, user=user)
    if session.status == TimerSession.Status.PAUSED:
        return session
    if session.status != TimerSession.Status.RUNNING:
        raise ValidationError({"status": [f"Cannot pause a {session.status} timer session."]})

    now = now_utc or timezone.now()
    session.accumulated_seconds = compute_elapsed_seconds(session, now)
    session.current_segment_started_at = None
    session.status = TimerSession.Status.PAUSED
    session.save(update_fields=["accumulated_seconds", "current_segment_started_at", "status", "updated_at"])
    return session


@transaction.atomic
def resume_timer_session(session_id, user, now_utc=None) -> TimerSession:
    """Resume a paused session idempotently."""
    session = TimerSession.objects.select_for_update().get(pk=session_id, user=user)
    if session.status == TimerSession.Status.RUNNING:
        return session
    if session.status != TimerSession.Status.PAUSED:
        raise ValidationError({"status": [f"Cannot resume a {session.status} timer session."]})

    now = now_utc or timezone.now()
    session.current_segment_started_at = now
    session.status = TimerSession.Status.RUNNING
    session.save(update_fields=["current_segment_started_at", "status", "updated_at"])
    return session


@transaction.atomic
def complete_timer_session(session_id, user, now_utc=None) -> TimerSession:
    """Finalize active duration, complete session idempotently, and update linked habit progress."""
    session = TimerSession.objects.select_for_update(of=("self",)).select_related("habit").get(pk=session_id, user=user)
    if session.status == TimerSession.Status.COMPLETED:
        return session
    if session.status == TimerSession.Status.CANCELLED:
        raise ValidationError({"status": ["Cannot complete a cancelled timer session."]})

    now = now_utc or timezone.now()
    session.accumulated_seconds = compute_elapsed_seconds(session, now)
    session.current_segment_started_at = None
    session.ended_at = now
    session.status = TimerSession.Status.COMPLETED
    session.save(
        update_fields=[
            "accumulated_seconds",
            "current_segment_started_at",
            "ended_at",
            "status",
            "updated_at",
        ]
    )

    is_focus_work = session.pomodoro_phase in ("", TimerSession.PomodoroPhase.FOCUS)
    if (
        session.habit
        and session.habit.status == Habit.Status.ACTIVE
        and is_focus_work
        and session.accumulated_seconds > 0
    ):
        if session.habit.tracking_type == Habit.TrackingType.DURATION:
            unit = (session.habit.unit or "").strip().lower()
            if unit.startswith("hr") or unit.startswith("hour"):
                delta = (Decimal(session.accumulated_seconds) / Decimal("3600")).quantize(Decimal("0.01"))
            elif unit.startswith("min"):
                delta = (Decimal(session.accumulated_seconds) / Decimal("60")).quantize(Decimal("0.01"))
            else:
                delta = Decimal(session.accumulated_seconds)
            record_habit_log(
                user=user,
                habit=session.habit,
                actual_value=delta,
                increment=True,
                note=session.notes,
            )
        elif session.habit.tracking_type == Habit.TrackingType.BOOLEAN:
            record_habit_log(
                user=user,
                habit=session.habit,
                status_value="completed",
                note=session.notes,
            )

    from apps.analytics.services import bump_user_analytics_cache
    from apps.gamification.services import handle_timer_completed_rewards

    handle_timer_completed_rewards(user=user, session=session)
    bump_user_analytics_cache(user.id)
    return session


@transaction.atomic
def cancel_timer_session(session_id, user, now_utc=None) -> TimerSession:
    """Cancel an active or paused session."""
    session = TimerSession.objects.select_for_update().get(pk=session_id, user=user)
    if session.status == TimerSession.Status.CANCELLED:
        return session
    if session.status == TimerSession.Status.COMPLETED:
        raise ValidationError({"status": ["Cannot cancel an already completed timer session."]})

    now = now_utc or timezone.now()
    session.current_segment_started_at = None
    session.ended_at = now
    session.status = TimerSession.Status.CANCELLED
    session.save(update_fields=["current_segment_started_at", "ended_at", "status", "updated_at"])
    return session


@transaction.atomic
def record_stopwatch_lap(session_id, user, now_utc=None) -> TimerSession:
    """Append a timestamped lap to a running stopwatch session."""
    session = TimerSession.objects.select_for_update().get(pk=session_id, user=user)
    if session.timer_type != TimerSession.TimerType.STOPWATCH:
        raise ValidationError({"timer_type": ["Laps are only supported for stopwatch sessions."]})
    if session.status != TimerSession.Status.RUNNING:
        raise ValidationError({"status": ["Laps can only be recorded while the stopwatch is running."]})

    now = now_utc or timezone.now()
    elapsed = compute_elapsed_seconds(session, now)
    laps = list(session.laps or [])
    laps.append(
        {
            "lap": len(laps) + 1,
            "elapsed_seconds": elapsed,
            "recorded_at": now.isoformat(),
        }
    )
    session.laps = laps
    session.save(update_fields=["laps", "updated_at"])
    return session


@transaction.atomic
def recover_abandoned_sessions(max_age_hours: int = 24, now_utc=None) -> int:
    """Pause stale running sessions older than max_age_hours to prevent runaway elapsed time."""
    now = now_utc or timezone.now()
    cutoff = now - timezone.timedelta(hours=max_age_hours)
    stale = TimerSession.objects.select_for_update().filter(
        status=TimerSession.Status.RUNNING,
        current_segment_started_at__lt=cutoff,
    )
    count = 0
    for session in stale:
        cap_end = session.current_segment_started_at + timezone.timedelta(hours=max_age_hours)
        session.accumulated_seconds = compute_elapsed_seconds(session, cap_end)
        session.current_segment_started_at = None
        session.status = TimerSession.Status.PAUSED
        session.save(update_fields=["accumulated_seconds", "current_segment_started_at", "status", "updated_at"])
        count += 1
    return count
