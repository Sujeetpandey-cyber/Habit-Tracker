from datetime import timedelta

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.gamification.models import Achievement
from apps.gamification.services import award_xp_once, unlock_achievement
from apps.habits.models import Habit
from apps.habits.services import create_habit_with_schedule, get_user_local_date


@pytest.mark.django_db
def test_offline_sync_idempotency():
    user = register_user(email="sync@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    habit = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Sync Habit", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today},
    )

    client = APIClient()
    client.force_authenticate(user=user)
    payload = {
        "operations": [
            {
                "operation_id": "op-uuid-123",
                "habit_id": str(habit.id),
                "payload": {"log_date": today.isoformat(), "status": "completed"},
            }
        ]
    }

    first = client.post(reverse("habit-sync"), payload, format="json")
    assert first.status_code == 200
    assert first.json()["data"]["results"][0]["replayed"] is False

    # Re-sending same operation_id must replay idempotently
    second = client.post(reverse("habit-sync"), payload, format="json")
    assert second.status_code == 200
    assert second.json()["data"]["results"][0]["replayed"] is True


@pytest.mark.django_db
def test_gamification_xp_idempotency_challenges_and_ai_coach():
    alice = register_user(email="alice_g@example.com", password="Password123!", timezone="UTC")
    bob = register_user(email="bob_g@example.com", password="Password123!", timezone="UTC")
    assert Achievement.objects.count() == 6

    # XP awarded once per reference
    assert award_xp_once(user=alice, event_type="habit_complete", reference_id="h1:2026-12-11", xp_amount=50) is True
    assert award_xp_once(user=alice, event_type="habit_complete", reference_id="h1:2026-12-11", xp_amount=50) is False
    unlock_achievement(user=alice, code="first_habit")

    client = APIClient()
    client.force_authenticate(user=alice)
    gam_resp = client.get(reverse("gamification-summary"))
    assert gam_resp.status_code == 200
    assert gam_resp.json()["data"]["total_xp"] == 75  # 50 + 25 from first_habit

    # Challenge & accountability group
    today = get_user_local_date(alice)
    ch_resp = client.post(
        reverse("challenge-list"),
        {
            "name": "7-Day Focus",
            "challenge_type": "weekly",
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=7)).isoformat(),
            "target_value": 7,
            "is_public": True,
        },
        format="json",
    )
    assert ch_resp.status_code == 201
    ch_id = ch_resp.json()["data"]["id"]

    grp_resp = client.post(reverse("accountability-group-list"), {"name": "Study Buddies"}, format="json")
    assert grp_resp.status_code == 201
    invite_code = grp_resp.json()["data"]["invite_code"]

    client.force_authenticate(user=bob)
    assert client.post(reverse("challenge-join", kwargs={"pk": ch_id})).status_code == 200
    assert (
        client.post(
            reverse("accountability-group-join-by-code"),
            {"invite_code": invite_code},
            format="json",
        ).status_code
        == 200
    )

    # AI Coach requires explicit consent first
    client.force_authenticate(user=alice)
    assert client.post(reverse("ai-coach-generate")).status_code == 403
    assert client.post(reverse("ai-coach-consent"), {"consented": True}, format="json").status_code == 200
    rec_resp = client.post(reverse("ai-coach-generate"))
    assert rec_resp.status_code == 201
    assert rec_resp.json()["data"]["provider_metadata"]["advisory_only"] is True


@pytest.mark.django_db
def test_auto_xp_on_habit_timer_and_goal_completion():
    from django.utils import timezone
    from apps.habits.services import record_habit_log
    from apps.timer.models import TimerSession
    from apps.timer.services import complete_timer_session, start_timer_session

    user = register_user(email="autoxp@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(user)
    habit = create_habit_with_schedule(
        user=user,
        habit_data={"name": "Auto XP Habit", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today},
    )
    record_habit_log(user=user, habit=habit, log_date=today, status_value="completed")
    # Habit (+10) + first_habit achievement (+25) = 35 XP
    assert user.gamification.total_xp == 35

    # Re-logging same habit/date must NOT award duplicate XP
    record_habit_log(user=user, habit=habit, log_date=today, status_value="completed")
    user.gamification.refresh_from_db()
    assert user.gamification.total_xp == 35

    # Timer >= 60s awards +15 XP -> 50 XP
    t0 = timezone.now() - timedelta(minutes=2)
    sess = start_timer_session(user=user, timer_type=TimerSession.TimerType.STOPWATCH, now_utc=t0)
    complete_timer_session(sess.id, user, now_utc=t0 + timedelta(minutes=2))
    user.gamification.refresh_from_db()
    assert user.gamification.total_xp == 50

    # Completing a goal awards +50 XP + first_goal achievement (+150 XP) -> 250 XP
    client = APIClient()
    client.force_authenticate(user=user)
    g_resp = client.post(
        reverse("goal-list"),
        {"name": "Finish Sprint", "measurement_method": "manual", "start_date": today.isoformat()},
        format="json",
    )
    gid = g_resp.json()["data"]["id"]
    patch_resp = client.patch(reverse("goal-detail", kwargs={"pk": gid}), {"status": "completed"}, format="json")
    assert patch_resp.status_code == 200
    user.gamification.refresh_from_db()
    assert user.gamification.total_xp == 250
