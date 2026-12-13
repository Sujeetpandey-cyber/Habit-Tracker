from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import GoalViewSet, ImportantEventViewSet, TodoTaskViewSet

router = DefaultRouter()
router.register("goals", GoalViewSet, basename="goal")
router.register("events", ImportantEventViewSet, basename="important-event")
router.register("todos", TodoTaskViewSet, basename="todo-task")

urlpatterns = [
    path("", include(router.urls)),
]
