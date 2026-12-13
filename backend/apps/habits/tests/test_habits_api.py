from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.habits.models import Habit, HabitCategory, HabitLog, HabitSchedule
from apps.habits.services import (
    calculate_habit_streaks,
    create_habit_with_schedule,
    get_user_local_date,
    is_habit_scheduled_for_date,
    record_habit_log,
)

User = get_user_model()


@pytest.fixture
def user_alice(db):
    return register_user(email="alice_habits@example.com", password="Password123!", timezone="UTC")


@pytest.fixture
def user_bob(db):
    return register_user(email="bob_habits@example.com", password="Password123!", timezone="UTC")


@pytest.mark.django_db
def test_system_categories_seeded():
    assert HabitCategory.objects.filter(is_system=True).count() == 9


@pytest.mark.django_db
def test_schedule_aware_streaks_weekdays_and_weekly_target(user_alice):
    today = get_user_local_date(user_alice)
    start = today - timedelta(days=14)

    # Mon/Wed/Fri habit
    mwf_habit = create_habit_with_schedule(
        user=user_alice,
        habit_data={
            "name": "Gym",
            "tracking_type": Habit.TrackingType.BOOLEAN,
            "start_date": start,
        },
        schedule_data={
            "frequency_type": HabitSchedule.FrequencyType.WEEKDAYS,
            "weekdays": [0, 2, 4],
            "effective_from": start,
        },
    )

    scheduled_days = []
    d = start
    while d <= today:
        if is_habit_scheduled_for_date(mwf_habit, d):
            scheduled_days.append(d)
        d += timedelta(days=1)

    # Log every scheduled day up to yesterday -> non-scheduled days must NOT break streak
    past_scheduled = [day for day in scheduled_days if day < today]
    for day in past_scheduled:
        record_habit_log(user=user_alice, habit=mwf_habit, log_date=day, status_value="completed")

    streaks = calculate_habit_streaks(mwf_habit, today)
    assert streaks["current_streak"] == len(past_scheduled)
    assert streaks["longest_streak"] == len(past_scheduled)

    # Miss 1 scheduled day (within 2-day relief!) -> streak preserved
    if len(past_scheduled) >= 4:
        HabitLog.objects.filter(habit=mwf_habit, log_date=past_scheduled[-2]).delete()
        recalc_1 = calculate_habit_streaks(mwf_habit, today)
        assert recalc_1["current_streak"] == len(past_scheduled) - 1
        assert recalc_1["relief_days_remaining"] == 2  # reset after completing past_scheduled[-1]

        # Miss 3 consecutive scheduled days -> streak resets to remaining days after the gap
        HabitLog.objects.filter(
            habit=mwf_habit,
            log_date__in=[past_scheduled[-4], past_scheduled[-3], past_scheduled[-2]],
        ).delete()
        recalc_3 = calculate_habit_streaks(mwf_habit, today)
        assert recalc_3["current_streak"] == 1
        assert recalc_3["longest_streak"] >= 1

    # Weekly-target habit: 3 times per week
    wt_start = today - timedelta(days=today.weekday() + 14)  # 2 full weeks ago Monday
    wt_habit = create_habit_with_schedule(
        user=user_alice,
        habit_data={
            "name": "Read",
            "tracking_type": Habit.TrackingType.BOOLEAN,
            "start_date": wt_start,
        },
        schedule_data={
            "frequency_type": HabitSchedule.FrequencyType.WEEKLY_TARGET,
            "weekly_target": 3,
            "effective_from": wt_start,
        },
    )
    # Complete 3 days in week 1 and 3 days in week 2
    for offset in (0, 1, 2, 7, 8, 9):
        record_habit_log(user=user_alice, habit=wt_habit, log_date=wt_start + timedelta(days=offset), status_value="completed")

    wt_streaks = calculate_habit_streaks(wt_habit, today)
    assert wt_streaks["current_streak"] == 2
    assert wt_streaks["longest_streak"] == 2


@pytest.mark.django_db
def test_numeric_and_duration_progress_and_isolation(user_alice, user_bob):
    client = APIClient()
    client.force_authenticate(user=user_alice)
    today = get_user_local_date(user_alice)

    # Create numeric habit (Drink 3 litres)
    create_resp = client.post(
        reverse("habit-list"),
        {
            "name": "Drink Water",
            "tracking_type": "numeric",
            "target_value": "3.00",
            "unit": "litres",
            "priority": "high",
            "start_date": today.isoformat(),
            "schedule": {"frequency_type": "daily", "effective_from": today.isoformat()},
        },
        format="json",
    )
    assert create_resp.status_code == 201
    habit_id = create_resp.json()["data"]["id"]

    # Partial log (2 / 3)
    log_resp1 = client.post(
        reverse("habit-logs", kwargs={"pk": habit_id}),
        {"actual_value": "2.00"},
        format="json",
    )
    assert log_resp1.status_code == 200
    assert log_resp1.json()["data"]["log"]["status"] == "partial"

    # Incremental log (+1.5 -> 3.5 -> completed, percentage capped at 100)
    log_resp2 = client.post(
        reverse("habit-logs", kwargs={"pk": habit_id}),
        {"actual_value": "1.50", "increment": True},
        format="json",
    )
    assert log_resp2.status_code == 200
    assert log_resp2.json()["data"]["log"]["status"] == "completed"
    assert Decimal(log_resp2.json()["data"]["log"]["actual_value"]) == Decimal("3.50")
    assert log_resp2.json()["data"]["log"]["progress_percentage"] == 100.0

    # Today endpoint
    today_resp = client.get(reverse("habit-today"))
    assert today_resp.status_code == 200
    assert len(today_resp.json()["data"]["habits"]) == 1

    # Bob cannot access or log Alice's habit
    client.force_authenticate(user=user_bob)
    assert client.get(reverse("habit-detail", kwargs={"pk": habit_id})).status_code == 404
    assert client.post(reverse("habit-logs", kwargs={"pk": habit_id}), {"actual_value": "1"}, format="json").status_code == 404

    # Alice archives habit -> excluded from /today/ while preserving history
    client.force_authenticate(user=user_alice)
    arch_resp = client.delete(reverse("habit-detail", kwargs={"pk": habit_id}))
    assert arch_resp.status_code == 200
    assert arch_resp.json()["data"]["status"] == "archived"
    assert len(client.get(reverse("habit-today")).json()["data"]["habits"]) == 0
    assert client.get(reverse("habit-logs", kwargs={"pk": habit_id})).json()["data"]["count"] == 1
