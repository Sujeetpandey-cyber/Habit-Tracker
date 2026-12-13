from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import HabitCategoryViewSet, HabitViewSet

router = DefaultRouter()
router.register("habits", HabitViewSet, basename="habit")
router.register("habit-categories", HabitCategoryViewSet, basename="habit-category")

urlpatterns = [
    path("", include(router.urls)),
]
