from datetime import timedelta

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.dashboard.services import classify_focus_tier
from apps.habits.models import Habit
from apps.habits.services import create_habit_with_schedule, get_user_local_date, record_habit_log


@pytest.mark.django_db
def test_dashboard_summary_and_calendar_colors():
    user = register_user(email="dash@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    two_days_ago = today - timedelta(days=2)
    yesterday = today - timedelta(days=1)

    h1 = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Exercise", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": two_days_ago},
    )
    h2 = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Meditate", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": two_days_ago},
    )

    # Complete both today -> 100%, green today
    record_habit_log(user=user, habit=h1, log_date=today, status_value="completed")
    record_habit_log(user=user, habit=h2, log_date=today, status_value="completed")
    # Complete 1 of 2 yesterday -> yellow yesterday; 0 of 2 two_days_ago -> red
    record_habit_log(user=user, habit=h1, log_date=yesterday, status_value="completed")

    client = APIClient()
    client.force_authenticate(user=user)

    dash_resp = client.get(reverse("dashboard-summary"))
    assert dash_resp.status_code == 200
    dash = dash_resp.json()["data"]
    assert dash["daily_progress"]["boolean_total_scheduled"] == 2
    assert dash["daily_progress"]["boolean_completed"] == 2
    assert dash["daily_progress"]["boolean_completion_percentage"] == 100.0
    assert dash["current_best_streak"] == 2
    assert len(dash["heatmap_days"]) == 365
    assert len(dash["week_days"]) == 7
    assert len(dash["habit_rows"]) == 2
    assert dash["total_tasks"] == 3
    assert dash["focus_tier"]["tier"] == "under_5h"

    assert classify_focus_tier(3600 * 3)["tier"] == "under_5h"
    assert classify_focus_tier(3600 * 7)["tier"] == "5_to_10h"
    assert classify_focus_tier(3600 * 12)["tier"] == "over_10h"

    cal_resp = client.get(reverse("calendar-history"), {"year": today.year, "month": today.month})
    assert cal_resp.status_code == 200
    day_map = {d["date"]: d["color"] for d in cal_resp.json()["data"]["days"]}
    assert day_map[today.isoformat()] == "green"
    if yesterday.month == today.month:
        assert day_map[yesterday.isoformat()] == "yellow"
    if two_days_ago.month == today.month:
        assert day_map[two_days_ago.isoformat()] == "red"

    analytics_resp = client.get(reverse("analytics-daily"))
    assert analytics_resp.status_code == 200
    assert analytics_resp.json()["data"]["completion_percentage"] == 100.0
