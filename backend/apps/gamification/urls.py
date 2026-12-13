from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import GamificationSummaryView, PersonalRewardViewSet

router = DefaultRouter()
router.register("gamification/rewards", PersonalRewardViewSet, basename="personal-reward")

urlpatterns = [
    path("gamification/", GamificationSummaryView.as_view(), name="gamification-summary"),
    path("", include(router.urls)),
]
