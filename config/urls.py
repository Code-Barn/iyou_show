from django.contrib import admin
from django.urls import include, path

from apps.core.views import healthz_view

urlpatterns = [
    path("healthz/", healthz_view, name="healthz"),
    path("health/", healthz_view, name="health"),
    path("admin/", admin.site.urls),
    path("", include("apps.core.urls")),
]
