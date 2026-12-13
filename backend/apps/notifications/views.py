from datetime import timedelta

from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.permissions import IsOwner
from common.responses import success_response
from .models import Notification, PushSubscription
from .serializers import (
    NotificationPreferenceSerializer,
    NotificationSerializer,
    PushSubscriptionSerializer,
)
from .services import get_or_create_preferences


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated, IsOwner]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        notif = self.get_object()
        notif.status = Notification.Status.READ
        notif.read_at = timezone.now()
        notif.save(update_fields=["status", "read_at"])
        return success_response(data=NotificationSerializer(notif).data, message="Notification marked as read.")

    @action(detail=False, methods=["post"], url_path="read-all")
    def read_all(self, request):
        now = timezone.now()
        updated = Notification.objects.filter(
            user=request.user,
        ).exclude(status=Notification.Status.READ).update(status=Notification.Status.READ, read_at=now)
        return success_response(data={"marked_read": updated}, message="All notifications marked as read.")

    @action(detail=True, methods=["post"])
    def snooze(self, request, pk=None):
        notif = self.get_object()
        minutes = int(request.data.get("minutes", 15))
        snooze_until = timezone.now() + timedelta(minutes=max(1, minutes))
        notif.snoozed_until = snooze_until
        notif.scheduled_at = snooze_until
        notif.status = Notification.Status.PENDING
        notif.save(update_fields=["snoozed_until", "scheduled_at", "status"])
        return success_response(data=NotificationSerializer(notif).data, message="Notification snoozed.")


class NotificationPreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=NotificationPreferenceSerializer, summary="Get notification preferences", tags=["Notifications"])
    def get(self, request):
        pref = get_or_create_preferences(request.user)
        return success_response(data=NotificationPreferenceSerializer(pref).data)

    @extend_schema(
        request=NotificationPreferenceSerializer,
        responses=NotificationPreferenceSerializer,
        summary="Update notification preferences",
        tags=["Notifications"],
    )
    def patch(self, request):
        pref = get_or_create_preferences(request.user)
        serializer = NotificationPreferenceSerializer(pref, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(data=serializer.data, message="Notification preferences updated.")


class PushSubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=PushSubscriptionSerializer,
        responses=PushSubscriptionSerializer,
        summary="Save browser push subscription",
        tags=["Notifications"],
    )
    def post(self, request):
        serializer = PushSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sub = serializer.save(user=request.user)
        return success_response(
            data=PushSubscriptionSerializer(sub).data,
            message="Push subscription saved.",
            status_code=status.HTTP_201_CREATED,
        )
