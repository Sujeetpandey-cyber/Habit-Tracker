from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.habits.models import Habit, HabitLog
from apps.habits.services import create_habit_with_schedule, get_user_local_date
from apps.timer.models import TimerSession
from apps.timer.services import (
    complete_timer_session,
    pause_timer_session,
    record_stopwatch_lap,
    resume_timer_session,
    start_timer_session,
)


@pytest.mark.django_db
def test_timer_timestamp_math_pause_excluded_and_idempotency():
    user = register_user(email="timer@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    study_habit = create_habit_with_schedule(
        user=user,
        habit_data={
            "name": "Cybersecurity Learning",
            "tracking_type": Habit.TrackingType.DURATION,
            "target_value": Decimal("60.00"),
            "unit": "minutes",
            "start_date": today,
        },
    )

    t0 = timezone.now() - timedelta(minutes=30)
    session = start_timer_session(
        user=user,
        timer_type=TimerSession.TimerType.POMODORO,
        habit=study_habit,
        planned_duration_seconds=1500,
        now_utc=t0,
    )

    # Single active session guard
    with pytest.raises(Exception):
        start_timer_session(user=user, timer_type=TimerSession.TimerType.STOPWATCH, now_utc=t0 + timedelta(seconds=10))

    # Pause after 10 minutes (600s)
    t_pause = t0 + timedelta(minutes=10)
    session = pause_timer_session(session.id, user, now_utc=t_pause)
    assert session.status == TimerSession.Status.PAUSED
    assert session.accumulated_seconds == 600

    # Idempotent repeated pause does not alter accumulated_seconds
    session = pause_timer_session(session.id, user, now_utc=t_pause + timedelta(minutes=5))
    assert session.accumulated_seconds == 600

    # Resume after 5-minute pause (paused time must NOT count!)
    t_resume = t_pause + timedelta(minutes=5)
    session = resume_timer_session(session.id, user, now_utc=t_resume)
    assert session.status == TimerSession.Status.RUNNING

    # Complete after another 5 minutes (300s) -> total 900s = 15 minutes
    t_end = t_resume + timedelta(minutes=5)
    session = complete_timer_session(session.id, user, now_utc=t_end)
    assert session.status == TimerSession.Status.COMPLETED
    assert session.accumulated_seconds == 900

    # Idempotent complete does not double-increment linked habit
    session = complete_timer_session(session.id, user, now_utc=t_end + timedelta(minutes=1))
    log = HabitLog.objects.get(habit=study_habit, log_date=today)
    assert log.actual_value == Decimal("15.00")
    assert log.status == HabitLog.Status.PARTIAL


@pytest.mark.django_db
def test_timer_api_stopwatch_laps_and_invalid_transitions():
    user = register_user(email="stopwatch@example.com", password="Password123!", timezone="UTC")
    client = APIClient()
    client.force_authenticate(user=user)

    start_resp = client.post(
        reverse("timer-session-list"),
        {"timer_type": "stopwatch"},
        format="json",
    )
    assert start_resp.status_code == 201
    sid = start_resp.json()["data"]["id"]

    # Active session recovery endpoint
    active_resp = client.get(reverse("timer-session-active"))
    assert active_resp.status_code == 200
    assert active_resp.json()["data"]["id"] == sid

    # Record lap
    lap_resp = client.post(reverse("timer-session-lap", kwargs={"pk": sid}))
    assert lap_resp.status_code == 200
    assert len(lap_resp.json()["data"]["laps"]) == 1

    # Cancel session
    cancel_resp = client.post(reverse("timer-session-cancel", kwargs={"pk": sid}))
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["data"]["status"] == "cancelled"

    # Cannot resume cancelled session
    bad_resume = client.post(reverse("timer-session-resume", kwargs={"pk": sid}))
    assert bad_resume.status_code == 400

    # Focus analytics endpoint works
    focus_resp = client.get(reverse("analytics-focus-time"))
    assert focus_resp.status_code == 200
    assert focus_resp.json()["data"]["total_seconds"] == 0
