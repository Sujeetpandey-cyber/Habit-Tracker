from rest_framework import serializers

from .models import Notification, NotificationPreference, PushSubscription


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "title",
            "message",
            "notification_type",
            "scheduled_at",
            "sent_at",
            "read_at",
            "snoozed_until",
            "status",
            "created_at",
        ]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            "in_app_enabled",
            "browser_push_enabled",
            "email_enabled",
            "habit_reminders",
            "goal_deadlines",
            "daily_planning_time",
            "evening_review_time",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]


class PushSubscriptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = PushSubscription
        fields = ["id", "endpoint", "p256dh", "auth", "created_at"]
        read_only_fields = ["id", "created_at"]
