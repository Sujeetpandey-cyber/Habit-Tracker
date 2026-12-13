from datetime import timedelta
from unittest.mock import patch

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.habits.models import Habit
from apps.habits.services import create_habit_with_schedule, get_user_local_date, record_habit_log
from apps.notifications.services import create_notification_idempotent
from apps.timer.models import TimerSession
from apps.timer.services import recover_abandoned_sessions, start_timer_session


@pytest.mark.django_db
def test_personal_rewards_redemption_and_perfect_week():
    user = register_user(email="rewards@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    start = today - timedelta(days=6)
    habit = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Daily Reading", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": start},
    )
    for i in range(7):
        record_habit_log(user=user, habit=habit, log_date=start + timedelta(days=i), status_value="completed")

    # 7 days * 10 XP (70) + first_habit (25) + streak_7 (100) + perfect_week (200) = 395 XP
    assert user.gamification.total_xp == 395

    client = APIClient()
    client.force_authenticate(user=user)
    r_too_expensive = client.post(
        reverse("personal-reward-list"),
        {"title": "New Keyboard", "xp_cost": 1000},
        format="json",
    )
    expensive_id = r_too_expensive.json()["data"]["id"]
    assert client.post(reverse("personal-reward-redeem", kwargs={"pk": expensive_id})).status_code == 400

    r_ok = client.post(
        reverse("personal-reward-list"),
        {"title": "Coffee Treat", "xp_cost": 100},
        format="json",
    )
    reward_id = r_ok.json()["data"]["id"]
    redeem_resp = client.post(reverse("personal-reward-redeem", kwargs={"pk": reward_id}))
    assert redeem_resp.status_code == 200
    assert redeem_resp.json()["data"]["redeemed_at"] is not None

    # Duplicate redemption rejected
    assert client.post(reverse("personal-reward-redeem", kwargs={"pk": reward_id})).status_code == 400

    summary = client.get(reverse("gamification-summary")).json()["data"]
    assert summary["total_xp"] == 395
    assert summary["spent_xp"] == 100
    assert summary["available_xp"] == 295


@pytest.mark.django_db
def test_challenge_leaderboard_accountability_privacy_and_encouragements():
    alice = register_user(email="alice_acc@example.com", password="Password123!", first_name="Alice", timezone="UTC")
    bob = register_user(email="bob_acc@example.com", password="Password123!", first_name="Bob", timezone="UTC")
    today = get_user_local_date(alice)

    shared_h = create_habit_with_schedule(
        user=alice,
        habit_data={"name": "Shared Run", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today},
    )
    private_h = create_habit_with_schedule(
        user=alice,
        habit_data={"name": "Private Therapy", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today},
    )

    client = APIClient()
    client.force_authenticate(user=alice)

    ch = client.post(
        reverse("challenge-list"),
        {
            "name": "3-Day Sprint",
            "challenge_type": "custom",
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=3)).isoformat(),
            "target_value": 3,
            "is_public": True,
        },
        format="json",
    ).json()["data"]
    assert client.post(reverse("challenge-progress", kwargs={"pk": ch["id"]}), {"increment": 3}, format="json").json()["data"]["status"] == "completed"
    lb = client.get(reverse("challenge-leaderboard", kwargs={"pk": ch["id"]})).json()["data"]["leaderboard"]
    assert lb[0]["progress"] == 3

    grp = client.post(reverse("accountability-group-list"), {"name": "Runners"}, format="json").json()["data"]
    client.post(
        reverse("accountability-group-share-habits", kwargs={"pk": grp["id"]}),
        {"habit_ids": [str(shared_h.id)]},
        format="json",
    )

    client.force_authenticate(user=bob)
    client.post(reverse("accountability-group-join-by-code"), {"invite_code": grp["invite_code"]}, format="json")
    prog = client.get(reverse("accountability-group-shared-progress", kwargs={"pk": grp["id"]})).json()["data"]["members"]
    alice_shared = [m["shared_habits"] for m in prog if m["display_name"] == "Alice"][0]
    assert [h["name"] for h in alice_shared] == ["Shared Run"]
    assert all(h["habit_id"] != str(private_h.id) for h in alice_shared)

    enc = client.post(
        reverse("accountability-group-encouragements", kwargs={"pk": grp["id"]}),
        {"message": "Keep going Alice!"},
        format="json",
    )
    assert enc.status_code == 201


@pytest.mark.django_db
def test_timer_goal_link_recovery_categories_export_and_ai_fallback(monkeypatch):
    user = register_user(email="complete@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    client = APIClient()
    client.force_authenticate(user=user)

    goal = client.post(
        reverse("goal-list"),
        {"name": "Finish Course", "measurement_method": "manual", "start_date": today.isoformat()},
        format="json",
    ).json()["data"]

    habit = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Study", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today},
    )
    record_habit_log(user=user, habit=habit, log_date=today, status_value="completed")

    # Start timer linked to goal
    t_resp = client.post(
        reverse("timer-session-list"),
        {"timer_type": "stopwatch", "goal_id": goal["id"]},
        format="json",
    )
    assert t_resp.status_code == 201
    assert t_resp.json()["data"]["goal"] == goal["id"]

    # Recover abandoned session > 24h old
    stale_sess = TimerSession.objects.get(pk=t_resp.json()["data"]["id"])
    stale_start = timezone.now() - timedelta(hours=30)
    TimerSession.objects.filter(pk=stale_sess.pk).update(current_segment_started_at=stale_start)
    assert recover_abandoned_sessions(max_age_hours=24) == 1
    stale_sess.refresh_from_db()
    assert stale_sess.status == TimerSession.Status.PAUSED
    assert stale_sess.accumulated_seconds == 24 * 3600

    # Category analytics & full export
    cat_resp = client.get(reverse("analytics-categories"))
    assert cat_resp.status_code == 200
    assert len(cat_resp.json()["data"]) >= 1

    export_resp = client.get(reverse("auth-export")).json()["data"]
    assert len(export_resp["habits"]) == 1
    assert len(export_resp["goals"]) == 1
    assert len(export_resp["timer_sessions"]) == 1

    # Notifications read-all
    create_notification_idempotent(user=user, title="N1", message="M1", dedup_key="k1")
    create_notification_idempotent(user=user, title="N2", message="M2", dedup_key="k2")
    assert client.post(reverse("notification-read-all")).json()["data"]["marked_read"] == 2

    # AI Coach fallback when external provider raises TimeoutError
    monkeypatch.setenv("AI_PROVIDER_API_KEY", "fake-key")
    client.post(reverse("ai-coach-consent"), {"consented": True}, format="json")
    with patch("apps.ai_coach.services._call_external_provider", side_effect=TimeoutError("timeout")):
        ai_resp = client.post(reverse("ai-coach-generate"))
        assert ai_resp.status_code == 201
        assert ai_resp.json()["data"]["provider_metadata"]["fallback_reason"] == "provider_error"
