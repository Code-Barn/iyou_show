from django.contrib import admin
from django.urls import include, path

from apps.core.views import (
    favicon_view,
    healthz_view,
    pwa_manifest_view,
    pwa_service_worker_view,
)

urlpatterns = [
    path("healthz/", healthz_view, name="healthz"),
    path("health/", healthz_view, name="health"),
    path("favicon.ico", favicon_view, name="root_favicon"),
    path("manifest.json", pwa_manifest_view, name="root_manifest"),
    path("sw.js", pwa_service_worker_view, name="root_service_worker"),
    path("admin/", admin.site.urls),
    path("", include("apps.core.urls")),
]
