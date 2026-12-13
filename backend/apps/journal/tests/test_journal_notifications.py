import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.notifications.models import Notification
from apps.notifications.services import create_notification_idempotent, dispatch_pending_notifications


@pytest.mark.django_db
def test_journal_privacy_search_and_notifications_dedup():
    alice = register_user(email="alice_j@example.com", password="Password123!", timezone="UTC")
    bob = register_user(email="bob_j@example.com", password="Password123!", timezone="UTC")

    client = APIClient()
    client.force_authenticate(user=alice)

    create_resp = client.post(
        reverse("journal-list"),
        {
            "entry_date": "2026-12-11",
            "title": "Deep Work Day",
            "content": "Completed two Pomodoro sessions without distraction.",
            "mood": "motivated",
        },
        format="json",
    )
    assert create_resp.status_code == 201
    entry_id = create_resp.json()["data"]["id"]

    # Search works
    search_resp = client.get(reverse("journal-list"), {"search": "Pomodoro"})
    assert search_resp.json()["data"]["count"] == 1

    # Bob cannot read Alice's private journal
    client.force_authenticate(user=bob)
    assert client.get(reverse("journal-detail", kwargs={"pk": entry_id})).status_code == 404

    # Notification idempotency and dispatch
    n1 = create_notification_idempotent(
        user=alice,
        title="Habit Reminder",
        message="Time to read!",
        dedup_key="alice-read-2026-12-11",
    )
    n2 = create_notification_idempotent(
        user=alice,
        title="Habit Reminder",
        message="Time to read!",
        dedup_key="alice-read-2026-12-11",
    )
    assert n1 is not None and n2 is None

    sent = dispatch_pending_notifications()
    assert sent == 1
    n1.refresh_from_db()
    assert n1.status == Notification.Status.SENT

    client.force_authenticate(user=alice)
    read_resp = client.post(reverse("notification-read", kwargs={"pk": str(n1.id)}))
    assert read_resp.status_code == 200
    assert read_resp.json()["data"]["status"] == "read"

    # 600-word daily limit enforcement & PDF export
    from apps.habits.services import get_user_local_date

    today = get_user_local_date(alice)
    too_long = " ".join(["word"] * 601)
    assert (
        client.post(
            reverse("journal-list"),
            {"entry_date": today.isoformat(), "content": too_long},
            format="json",
        ).status_code
        == 400
    )
    ok_400 = " ".join(["study"] * 400)
    assert (
        client.post(
            reverse("journal-list"),
            {"entry_date": today.isoformat(), "content": ok_400},
            format="json",
        ).status_code
        == 201
    )
    # Cumulative > 600 on same date rejected
    extra_205 = " ".join(["notes"] * 205)
    assert (
        client.post(
            reverse("journal-list"),
            {"entry_date": today.isoformat(), "content": extra_205},
            format="json",
        ).status_code
        == 400
    )

    pdf_resp = client.get(reverse("journal-export-pdf"))
    assert pdf_resp.status_code == 200
    assert pdf_resp["Content-Type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    # Browser push subscription & preference graceful dispatch without VAPID keys
    client.patch(reverse("notification-preferences"), {"browser_push_enabled": True}, format="json")
    sub_resp = client.post(
        reverse("push-subscriptions"),
        {"endpoint": "https://push.example.com/sub1", "p256dh": "key1", "auth": "auth1"},
        format="json",
    )
    assert sub_resp.status_code == 201
    n3 = create_notification_idempotent(
        user=alice,
        title="Evening Review",
        message="Wrap up your targets",
        dedup_key="alice-evening-review-test",
    )
    assert n3 is not None
    assert dispatch_pending_notifications() == 1
