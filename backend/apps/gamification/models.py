import uuid

from django.conf import settings
from django.db import models


class UserGamificationProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="gamification",
    )
    total_xp = models.PositiveIntegerField(default=0)
    spent_xp = models.PositiveIntegerField(default=0)
    level = models.PositiveSmallIntegerField(default=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_gamification_profiles"

    @property
    def available_xp(self) -> int:
        return max(0, self.total_xp - self.spent_xp)


class XPEvent(models.Model):
    """Idempotent XP award log preventing duplicate points for the same qualifying event."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="xp_events",
    )
    event_type = models.CharField(max_length=50)
    reference_id = models.CharField(max_length=128)
    xp_amount = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "xp_events"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "event_type", "reference_id"],
                name="unique_xp_event_per_ref",
            ),
        ]


class Achievement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField()
    rule_type = models.CharField(max_length=40)
    rule_threshold = models.PositiveIntegerField(default=1)
    xp_reward = models.PositiveIntegerField(default=50)

    class Meta:
        db_table = "achievements"


class UserAchievement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="achievements",
    )
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_achievements"
        constraints = [
            models.UniqueConstraint(fields=["user", "achievement"], name="unique_user_achievement"),
        ]


class PersonalReward(models.Model):
    """User-defined personal rewards redeemable with earned XP."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="personal_rewards",
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    xp_cost = models.PositiveIntegerField(default=100)
    redeemed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_rewards"
        ordering = ["-created_at"]
