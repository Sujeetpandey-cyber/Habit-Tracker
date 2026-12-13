from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AccountabilityGroupViewSet, ChallengeViewSet

router = DefaultRouter()
router.register("challenges", ChallengeViewSet, basename="challenge")
router.register("accountability-groups", AccountabilityGroupViewSet, basename="accountability-group")

urlpatterns = [
    path("", include(router.urls)),
]
