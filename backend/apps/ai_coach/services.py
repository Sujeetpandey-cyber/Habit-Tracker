import json
import os
import urllib.error
import urllib.request
from datetime import timedelta

from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, Throttled

from apps.analytics.services import compute_period_habit_stats
from apps.habits.services import get_user_local_date
from .models import AICoachConsent, AIRecommendation

DAILY_AI_LIMIT = 10


def _build_local_advisory(pct: float, scheduled_habits: int) -> str:
    if pct < 50:
        return (
            f"Your 7-day completion rate is {pct}% across {scheduled_habits} scheduled slots. "
            "Consider lowering initial targets or switching one habit to specific weekdays until consistency rises above 70%."
        )
    if pct < 85:
        return (
            f"Solid momentum at {pct}% over the past 7 days. Pairing pending habits with a "
            "25-minute Pomodoro session can help close remaining gaps."
        )
    return (
        f"Excellent consistency ({pct}% over 7 days)! You are ready to link your top habits to "
        "a milestone goal in the Goals module."
    )


def _call_external_provider(*, api_key: str, pct: float, scheduled: int, completed: int, focus_seconds: int) -> str:
    base_url = os.environ.get("AI_PROVIDER_BASE_URL", "https://api.openai.com/v1/chat/completions")
    model = os.environ.get("AI_PROVIDER_MODEL", "gpt-4o-mini")
    prompt = (
        "Provide 2 concise, actionable, advisory-only habit coaching tips for a user with "
        f"7-day completion rate={pct}% ({completed}/{scheduled} habits) and focus_minutes={focus_seconds // 60}. "
        "Do not assume personal details."
    )
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a concise personal habit coach."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 180,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        base_url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return payload["choices"][0]["message"]["content"].strip()


def generate_advisory_recommendation(user) -> AIRecommendation:
    """Generate an advisory productivity recommendation after verifying consent and daily quota."""
    consent = AICoachConsent.objects.filter(user=user).first()
    if not consent or not consent.consented:
        raise PermissionDenied("Explicit AI Coach consent is required before analyzing your activity.")

    today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if AIRecommendation.objects.filter(user=user, created_at__gte=today_start).count() >= DAILY_AI_LIMIT:
        raise Throttled(detail="Daily AI Coach generation limit reached.")

    today = get_user_local_date(user)
    stats = compute_period_habit_stats(user, today - timedelta(days=6), today)
    pct = stats["completion_percentage"]

    api_key = os.environ.get("AI_PROVIDER_API_KEY", "").strip()
    if not api_key:
        advice = _build_local_advisory(pct, stats["scheduled_habits"])
        metadata = {"provider": "local-advisory-fallback", "advisory_only": True}
    else:
        try:
            advice = _call_external_provider(
                api_key=api_key,
                pct=pct,
                scheduled=stats["scheduled_habits"],
                completed=stats["completed_habits"],
                focus_seconds=stats["total_focus_seconds"],
            )
            metadata = {"provider": "external-openai-compatible", "advisory_only": True}
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError):
            advice = _build_local_advisory(pct, stats["scheduled_habits"])
            metadata = {"provider": "local-advisory-fallback", "fallback_reason": "provider_error", "advisory_only": True}

    return AIRecommendation.objects.create(
        user=user,
        recommendation_type="weekly_coaching",
        recommendation_text=advice,
        provider_metadata=metadata,
    )
