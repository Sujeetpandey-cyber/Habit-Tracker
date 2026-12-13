import uuid

from django.conf import settings
from django.db import models


class JournalEntry(models.Model):
    """Private daily user journal reflection."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="journal_entries",
    )
    entry_date = models.DateField()
    title = models.CharField(max_length=200, blank=True)
    content = models.TextField()
    mood = models.CharField(max_length=24, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "journal_entries"
        ordering = ["-entry_date", "-created_at"]
        indexes = [
            models.Index(fields=["user", "entry_date"], name="journal_user_date_idx"),
        ]

    def __str__(self) -> str:
        return f"Journal({self.entry_date})"


class MoodLog(models.Model):
    """User mood tracking log."""

    class Mood(models.TextChoices):
        HAPPY = "happy", "Happy"
        MOTIVATED = "motivated", "Motivated"
        NEUTRAL = "neutral", "Neutral"
        STRESSED = "stressed", "Stressed"
        TIRED = "tired", "Tired"
        SAD = "sad", "Sad"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mood_logs",
    )
    mood = models.CharField(max_length=24, choices=Mood.choices)
    note = models.TextField(blank=True)
    recorded_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "mood_logs"
        ordering = ["-recorded_at"]

    def __str__(self) -> str:
        return f"{self.mood} @ {self.recorded_at}"
