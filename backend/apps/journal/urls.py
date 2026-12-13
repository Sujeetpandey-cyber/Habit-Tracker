from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import JournalEntryViewSet, MoodLogViewSet

router = DefaultRouter()
router.register("journal", JournalEntryViewSet, basename="journal")
router.register("moods", MoodLogViewSet, basename="mood")

urlpatterns = [
    path("", include(router.urls)),
]
