from django.urls import path

from apps.core import views
from apps.core.auth_pkce import (
    PKCEOIDCAuthenticationCallbackView,
    PKCEOIDCAuthenticationRequestView,
    PKCEOIDCLogoutView,
)

urlpatterns = [
    # OIDC PKCE Auth (OMNI_SOCIAL_AUTH_STANDARDIZATION)
    path(
        "oidc/authenticate/",
        PKCEOIDCAuthenticationRequestView.as_view(),
        name="oidc_authentication_init",
    ),
    path(
        "oidc/callback/",
        PKCEOIDCAuthenticationCallbackView.as_view(),
        name="oidc_authentication_callback",
    ),
    path(
        "oidc/logout/",
        PKCEOIDCLogoutView.as_view(),
        name="oidc_logout",
    ),
    # PWA Endpoints
    path("favicon.ico", views.favicon_view, name="favicon"),
    path("manifest.json", views.pwa_manifest_view, name="pwa_manifest"),
    path("sw.js", views.pwa_service_worker_view, name="pwa_sw"),
    # Health Probe
    path("healthz/", views.healthz_view, name="healthz"),
    path("health/", views.healthz_view, name="health"),
    # Channels & Video Index
    path("", views.ChannelListView.as_view(), name="channel_list"),
    path("channels/", views.ChannelListView.as_view()),
    path("sync/", views.SyncView.as_view(), name="sync_channel"),
    path("@<slug:handle>/", views.ChannelDetailView.as_view(), name="channel_detail"),
    path("channel/@<slug:handle>/", views.ChannelDetailView.as_view()),
    path("channel/<slug:handle>/", views.ChannelDetailView.as_view()),
    path("v/<uuid:video_id>/", views.VideoDetailView.as_view(), name="video_detail"),
    # APIs
    path("api/v1/sync/", views.SyncApiView.as_view(), name="api_sync"),
    path(
        "api/v1/videos/<uuid:video_id>/resolve/",
        views.PlaybackResolveApiView.as_view(),
        name="api_resolve_playback",
    ),
]
