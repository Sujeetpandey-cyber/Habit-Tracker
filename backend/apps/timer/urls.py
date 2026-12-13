from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import TimerPresetViewSet, TimerSessionViewSet

router = DefaultRouter()
router.register("sessions", TimerSessionViewSet, basename="timer-session")
router.register("presets", TimerPresetViewSet, basename="timer-preset")

urlpatterns = [
    path("", include(router.urls)),
]
