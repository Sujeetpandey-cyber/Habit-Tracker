import uuid

from django.conf import settings
from django.db import models


class AICoachConsent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_consent",
    )
    consented = models.BooleanField(default=False)
    consented_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "ai_coach_consents"


class AIRecommendation(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        APPLIED = "applied", "Applied"
        DISMISSED = "dismissed", "Dismissed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_recommendations",
    )
    recommendation_type = models.CharField(max_length=50, default="weekly_coaching")
    recommendation_text = models.TextField()
    provider_metadata = models.JSONField(default=dict, blank=True)
    user_feedback = models.CharField(max_length=32, blank=True, default="none")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ai_recommendations"
        ordering = ["-created_at"]
