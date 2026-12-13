from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AICoachConsentView, AIRecommendationViewSet, GenerateRecommendationView

router = DefaultRouter()
router.register("ai-coach/recommendations", AIRecommendationViewSet, basename="ai-recommendation")

urlpatterns = [
    path("ai-coach/consent/", AICoachConsentView.as_view(), name="ai-coach-consent"),
    path("ai-coach/generate/", GenerateRecommendationView.as_view(), name="ai-coach-generate"),
    path("", include(router.urls)),
]
