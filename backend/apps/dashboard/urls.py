from django.urls import path

from .views import CalendarView, DashboardView

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard-summary"),
    path("calendar/", CalendarView.as_view(), name="calendar-history"),
]
