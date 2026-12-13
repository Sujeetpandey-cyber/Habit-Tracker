from django.db.models import Sum
from rest_framework import serializers

from .models import JournalEntry, MoodLog

MAX_WORDS_PER_DAY = 600


def count_words(text: str) -> int:
    return len([w for w in (text or "").split() if w.strip()])


class JournalEntrySerializer(serializers.ModelSerializer):
    word_count = serializers.SerializerMethodField()

    class Meta:
        model = JournalEntry
        fields = ["id", "entry_date", "title", "content", "mood", "word_count", "created_at", "updated_at"]
        read_only_fields = ["id", "word_count", "created_at", "updated_at"]

    def get_word_count(self, obj: JournalEntry) -> int:
        return count_words(obj.content)

    def validate(self, attrs):
        request = self.context.get("request")
        content = attrs.get("content", getattr(self.instance, "content", ""))
        entry_date = attrs.get("entry_date", getattr(self.instance, "entry_date", None))
        words = count_words(content)
        if words > MAX_WORDS_PER_DAY:
            raise serializers.ValidationError(
                {"content": [f"Journal entry cannot exceed {MAX_WORDS_PER_DAY} words (got {words})."]}
            )

        if request and request.user.is_authenticated and entry_date is not None:
            qs = JournalEntry.objects.filter(user=request.user, entry_date=entry_date)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            existing_words = sum(count_words(item.content) for item in qs)
            if existing_words + words > MAX_WORDS_PER_DAY:
                remaining = max(0, MAX_WORDS_PER_DAY - existing_words)
                raise serializers.ValidationError(
                    {
                        "content": [
                            f"Daily limit is {MAX_WORDS_PER_DAY} words. You have {remaining} words remaining for {entry_date}."
                        ]
                    }
                )
        return attrs


class MoodLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = MoodLog
        fields = ["id", "mood", "note", "recorded_at", "created_at"]
        read_only_fields = ["id", "created_at"]
