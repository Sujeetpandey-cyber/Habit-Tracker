import pytest
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.ai_coach.models import AIRecommendation
from apps.challenges.models import AccountabilityGroup, GroupMember
from apps.gamification.models import PersonalReward
from apps.goals.models import Goal
from apps.habits.models import Habit
from apps.habits.services import create_habit_with_schedule, get_user_local_date
from apps.journal.models import JournalEntry, MoodLog
from apps.notifications.services import create_notification_idempotent
from apps.timer.models import TimerPreset, TimerSession
from apps.timer.services import start_timer_session


@pytest.mark.django_db
def test_unauthenticated_and_invalid_jwt_rejected():
    client = APIClient()
    protected_urls = [
        reverse("auth-profile"),
        reverse("habit-list"),
        reverse("dashboard-summary"),
        reverse("calendar-history"),
        reverse("timer-session-list"),
        reverse("goal-list"),
        reverse("journal-list"),
        reverse("notification-list"),
        reverse("gamification-summary"),
        reverse("ai-coach-consent"),
    ]
    for url in protected_urls:
        assert client.get(url).status_code == 401

    client.credentials(HTTP_AUTHORIZATION="Bearer invalid.jwt.token")
    assert client.get(reverse("habit-list")).status_code == 401


@pytest.mark.django_db
def test_cross_user_idor_isolation_across_all_modules():
    alice = register_user(email="sec_alice@example.com", password="Password123!", timezone="UTC")
    bob = register_user(email="sec_bob@example.com", password="Password123!", timezone="UTC")
    today = get_user_local_date(alice)

    habit = create_habit_with_schedule(
        user=alice,
        habit_data={"name": "Alice Habit", "tracking_type": Habit.TrackingType.BOOLEAN, "start_date": today},
    )
    goal = Goal.objects.create(user=alice, name="Alice Goal", start_date=today)
    timer = start_timer_session(user=alice, timer_type=TimerSession.TimerType.STOPWATCH)
    preset = TimerPreset.objects.create(user=alice, name="Alice Preset", timer_type=TimerSession.TimerType.POMODORO)
    journal = JournalEntry.objects.create(user=alice, entry_date=today, content="Private secret journal")
    mood = MoodLog.objects.create(user=alice, mood=MoodLog.Mood.HAPPY, recorded_at="2026-12-11T10:00:00Z")
    notif = create_notification_idempotent(user=alice, title="Private", message="Secret", dedup_key="sec-n1")
    reward = PersonalReward.objects.create(user=alice, title="Alice Reward", xp_cost=50)
    rec = AIRecommendation.objects.create(user=alice, recommendation_text="Alice AI tip")
    grp = AccountabilityGroup.objects.create(name="Alice Only Group", owner=alice, invite_code="secret123")
    GroupMember.objects.create(group=grp, user=alice)

    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)

    isolated_urls = [
        reverse("habit-detail", kwargs={"pk": habit.id}),
        reverse("goal-detail", kwargs={"pk": goal.id}),
        reverse("timer-session-detail", kwargs={"pk": timer.id}),
        reverse("timer-preset-detail", kwargs={"pk": preset.id}),
        reverse("journal-detail", kwargs={"pk": journal.id}),
        reverse("mood-detail", kwargs={"pk": mood.id}),
        reverse("notification-detail", kwargs={"pk": notif.id}),
        reverse("personal-reward-detail", kwargs={"pk": reward.id}),
        reverse("ai-recommendation-detail", kwargs={"pk": rec.id}),
        reverse("accountability-group-detail", kwargs={"pk": grp.id}),
    ]
    for url in isolated_urls:
        assert bob_client.get(url).status_code == 404


@pytest.mark.django_db
def test_login_rate_limiting():
    cache.clear()
    client = APIClient()
    login_url = reverse("auth-login")
    statuses = []
    for _ in range(12):
        resp = client.post(
            login_url,
            {"email": "nonexistent@example.com", "password": "WrongPassword123!"},
            format="json",
        )
        statuses.append(resp.status_code)
    assert 429 in statuses
