from django.urls import path

from .views import (
    AnalyticsExportView,
    CategoryAnalyticsView,
    DailyAnalyticsView,
    FocusTimeAnalyticsView,
    HabitAnalyticsView,
    MonthlyAnalyticsView,
    WeeklyAnalyticsView,
)

urlpatterns = [
    path("daily/", DailyAnalyticsView.as_view(), name="analytics-daily"),
    path("weekly/", WeeklyAnalyticsView.as_view(), name="analytics-weekly"),
    path("monthly/", MonthlyAnalyticsView.as_view(), name="analytics-monthly"),
    path("habits/", HabitAnalyticsView.as_view(), name="analytics-habits"),
    path("categories/", CategoryAnalyticsView.as_view(), name="analytics-categories"),
    path("focus-time/", FocusTimeAnalyticsView.as_view(), name="analytics-focus-time"),
    path("export/", AnalyticsExportView.as_view(), name="analytics-export"),
]
