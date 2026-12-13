from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.habits.models import Habit
from apps.habits.services import create_habit_with_schedule, get_user_local_date
from apps.timer.models import TimerSession
from apps.timer.services import complete_timer_session, start_timer_session

User = get_user_model()


@pytest.mark.django_db
def test_admin_panel_login_tracking_and_session_revoke():
    admin = User.objects.create_superuser(email="admin@example.com", password="AdminPassword123!")
    logged_in_user = register_user(email="active_u@example.com", password="Password123!", timezone="UTC")
    never_user = register_user(email="never_u@example.com", password="Password123!", timezone="UTC")

    client = APIClient()
    # Non-admin cannot access admin users list
    client.force_authenticate(user=logged_in_user)
    assert client.get(reverse("admin-users-list")).status_code == 403

    # Log in active_u via API so last_login is set and JWT token exists
    anon = APIClient()
    login_res = anon.post(
        reverse("auth-login"),
        {"email": "active_u@example.com", "password": "Password123!"},
        format="json",
    )
    assert login_res.status_code == 200
    refresh_tok = login_res.json()["data"]["refresh"]

    client.force_authenticate(user=admin)
    resp = client.get(reverse("admin-users-list"))
    assert resp.status_code == 200
    data = resp.json()["data"]
    by_email = {u["email"]: u for u in data["users"]}
    assert by_email["active_u@example.com"]["has_logged_in"] is True
    assert by_email["never_u@example.com"]["has_logged_in"] is False

    # Revoke active_u sessions -> refresh token becomes blacklisted
    rev = client.post(reverse("admin-user-revoke", kwargs={"user_id": logged_in_user.id}))
    assert rev.status_code == 200
    assert anon.post(reverse("auth-token-refresh"), {"refresh": refresh_tok}, format="json").status_code == 401

    # Grant and revoke staff status
    staff_res = client.post(reverse("admin-user-toggle-staff", kwargs={"user_id": logged_in_user.id}))
    assert staff_res.status_code == 200
    assert staff_res.json()["data"]["is_staff"] is True
    assert client.post(reverse("admin-user-toggle-staff", kwargs={"user_id": logged_in_user.id})).json()["data"]["is_staff"] is False


@pytest.mark.django_db
def test_duration_hours_and_events_excluded_from_streak():
    user = register_user(email="student@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    study_habit = create_habit_with_schedule(
        user=user,
        habit_data={
            "name": "Deep Study",
            "tracking_type": Habit.TrackingType.DURATION,
            "target_value": Decimal("2.00"),
            "unit": "hours",
            "start_date": today,
        },
    )

    t0 = timezone.now() - timedelta(minutes=30)
    sess = start_timer_session(user=user, timer_type=TimerSession.TimerType.POMODORO, habit=study_habit, now_utc=t0)
    complete_timer_session(sess.id, user, now_utc=t0 + timedelta(minutes=30))
    # 1800 seconds = 0.50 hours
    assert study_habit.logs.get(log_date=today).actual_value == Decimal("0.50")

    client = APIClient()
    client.force_authenticate(user=user)
    ev_resp = client.post(
        reverse("important-event-list"),
        {"title": "Final Exam", "event_date": (today + timedelta(days=5)).isoformat(), "event_type": "exam"},
        format="json",
    )
    assert ev_resp.status_code == 201
    assert ev_resp.json()["data"]["days_remaining"] == 5

    # Important event does not alter main habit streak
    dash = client.get(reverse("dashboard-summary")).json()["data"]
    assert dash["current_best_streak"] == 0
    assert dash["upcoming_events"][0]["title"] == "Final Exam"

    todo = client.post(reverse("todo-task-list"), {"title": "Buy notebook"}, format="json")
    assert todo.status_code == 201
    tid = todo.json()["data"]["id"]
    assert client.post(reverse("todo-task-toggle", kwargs={"pk": tid})).json()["data"]["is_completed"] is True

    # Edit ImportantEvent date & title
    ev_id = ev_resp.json()["data"]["id"]
    ev_patch = client.patch(
        reverse("important-event-detail", kwargs={"pk": ev_id}),
        {"title": "Midterm Exam", "event_date": (today + timedelta(days=2)).isoformat()},
        format="json",
    )
    assert ev_patch.status_code == 200
    assert ev_patch.json()["data"]["title"] == "Midterm Exam"

    # Calendar includes compact has_event indicator for that date
    ev_day = today + timedelta(days=2)
    cal = client.get(reverse("calendar-history"), {"year": ev_day.year, "month": ev_day.month}).json()["data"]["days"]
    day_entry = [d for d in cal if d["date"] == ev_day.isoformat()][0]
    assert day_entry["has_event"] is True

    # Standard goal connected to streak vs Competitive Exam tracked separately
    g_std = client.post(
        reverse("goal-list"),
        {
            "name": "Daily Coding Goal",
            "goal_type": "standard",
            "measurement_method": "linked_habits",
            "start_date": today.isoformat(),
            "deadline": (today + timedelta(days=30)).isoformat(),
        },
        format="json",
    ).json()["data"]
    assert g_std["tracking_info"]["streak_connected"] is True

    g_exam = client.post(
        reverse("goal-list"),
        {
            "name": "UPSC / JEE Long Prep",
            "goal_type": "competitive_exam",
            "measurement_method": "milestones",
            "start_date": (today - timedelta(days=10)).isoformat(),
            "deadline": (today + timedelta(days=180)).isoformat(),
        },
        format="json",
    ).json()["data"]
    assert g_exam["tracking_info"]["is_competitive_exam"] is True
    assert g_exam["tracking_info"]["streak_connected"] is False
    assert g_exam["tracking_info"]["days_remaining"] == 180
