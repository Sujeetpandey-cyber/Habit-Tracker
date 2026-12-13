from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from common.views import HealthCheckView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", HealthCheckView.as_view(), name="health-check"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.habits.urls")),
    path("api/v1/", include("apps.dashboard.urls")),
    path("api/v1/timer/", include("apps.timer.urls")),
    path("api/v1/", include("apps.goals.urls")),
    path("api/v1/", include("apps.journal.urls")),
    path("api/v1/", include("apps.notifications.urls")),
    path("api/v1/", include("apps.gamification.urls")),
    path("api/v1/", include("apps.challenges.urls")),
    path("api/v1/", include("apps.ai_coach.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
