from datetime import timedelta

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.habits.models import Habit
from apps.habits.services import create_habit_with_schedule, get_user_local_date, record_habit_log


@pytest.mark.django_db
def test_goals_milestones_linked_habits_and_csv_export():
    user = register_user(email="goals@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    client = APIClient()
    client.force_authenticate(user=user)

    # Milestone goal
    g_resp = client.post(
        reverse("goal-list"),
        {
            "name": "Learn Python",
            "measurement_method": "milestones",
            "start_date": today.isoformat(),
            "deadline": (today + timedelta(days=60)).isoformat(),
        },
        format="json",
    )
    assert g_resp.status_code == 201
    gid = g_resp.json()["data"]["id"]

    m1 = client.post(reverse("goal-add-milestone", kwargs={"pk": gid}), {"title": "Syntax"}, format="json")
    m2 = client.post(reverse("goal-add-milestone", kwargs={"pk": gid}), {"title": "Django"}, format="json")
    assert m1.status_code == 201 and m2.status_code == 201
    m1_id = m1.json()["data"]["id"]

    toggle_resp = client.post(
        reverse("goal-toggle-milestone", kwargs={"pk": gid, "milestone_id": m1_id})
    )
    assert toggle_resp.status_code == 200
    assert toggle_resp.json()["data"]["goal"]["progress_percentage"] == 50.0

    # Linked-habit goal
    habit = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Code daily", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today - timedelta(days=1)},
    )
    record_habit_log(user=user, habit=habit, log_date=today - timedelta(days=1), status_value="completed")
    g2_resp = client.post(
        reverse("goal-list"),
        {
            "name": "Daily Coding Consistency",
            "measurement_method": "linked_habits",
            "start_date": (today - timedelta(days=1)).isoformat(),
        },
        format="json",
    )
    g2_id = g2_resp.json()["data"]["id"]
    link_resp = client.post(reverse("goal-link-habit", kwargs={"pk": g2_id}), {"habit_id": str(habit.id)}, format="json")
    assert link_resp.status_code == 201

    g2_detail = client.get(reverse("goal-detail", kwargs={"pk": g2_id}))
    assert g2_detail.json()["data"]["progress_percentage"] == 50.0  # 1 of 2 days completed

    # CSV export
    export_resp = client.get(reverse("analytics-export"))
    assert export_resp.status_code == 200
    assert "text/csv" in export_resp["Content-Type"]
    assert b"Date,Scheduled Habits,Completed Habits,Completion Percentage" in export_resp.content

    # PDF export
    pdf_resp = client.get(reverse("analytics-export"), {"file_format": "pdf"})
    assert pdf_resp.status_code == 200
    assert pdf_resp["Content-Type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")
