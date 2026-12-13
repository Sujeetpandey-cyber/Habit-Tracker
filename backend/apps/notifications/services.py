import json
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Notification, NotificationPreference, PushSubscription

logger = logging.getLogger("habitflow.notifications")


def get_or_create_preferences(user) -> NotificationPreference:
    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    return pref


def create_notification_idempotent(
    *,
    user,
    title: str,
    message: str,
    notification_type: str = "habit_reminder",
    scheduled_at=None,
    dedup_key: str | None = None,
) -> Notification | None:
    """Create a notification record while suppressing duplicates by dedup_key."""
    try:
        with transaction.atomic():
            return Notification.objects.create(
                user=user,
                title=title,
                message=message,
                notification_type=notification_type,
                scheduled_at=scheduled_at or timezone.now(),
                dedup_key=dedup_key,
            )
    except IntegrityError:
        return None


def _send_web_push(notif: Notification) -> None:
    vapid_private_key = getattr(settings, "VAPID_PRIVATE_KEY", "")
    if not vapid_private_key:
        return
    try:
        from pywebpush import WebPushException, webpush  # type: ignore[import-not-found]
    except ImportError:
        return

    claims_email = getattr(settings, "VAPID_CLAIMS_EMAIL", "mailto:support@habitflow.app")
    payload = json.dumps({"title": notif.title, "body": notif.message, "type": notif.notification_type})
    for sub in PushSubscription.objects.filter(user=notif.user):
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=vapid_private_key,
                vapid_claims={"sub": claims_email},
            )
        except WebPushException as exc:
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            if status_code in (404, 410):
                sub.delete()
            else:
                logger.warning("Web push failed for user=%s: %s", notif.user_id, exc)


def dispatch_pending_notifications(now_utc=None) -> int:
    """Deliver due pending notifications respecting user preferences."""
    now = now_utc or timezone.now()
    due = Notification.objects.filter(
        status=Notification.Status.PENDING,
        scheduled_at__lte=now,
    ).select_related("user")

    sent_count = 0
    for notif in due:
        pref = get_or_create_preferences(notif.user)
        try:
            if pref.email_enabled:
                send_mail(
                    subject=notif.title,
                    message=notif.message,
                    from_email=None,
                    recipient_list=[notif.user.email],
                    fail_silently=False,
                )
            if pref.browser_push_enabled:
                _send_web_push(notif)
            notif.status = Notification.Status.SENT
            notif.sent_at = now
            notif.save(update_fields=["status", "sent_at"])
            sent_count += 1
        except Exception:
            notif.status = Notification.Status.FAILED
            notif.save(update_fields=["status"])
    return sent_count
