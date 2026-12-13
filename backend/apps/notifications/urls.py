from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import NotificationPreferenceView, NotificationViewSet, PushSubscriptionView

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("notification-preferences/", NotificationPreferenceView.as_view(), name="notification-preferences"),
    path("notifications/push-subscriptions/", PushSubscriptionView.as_view(), name="push-subscriptions"),
    path("", include(router.urls)),
]
