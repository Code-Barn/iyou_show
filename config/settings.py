"""
Django settings for iyou_show (show.iyou.me).

Zero-Custody Video Channel Indexer & Multi-Source Plyr.js Satellite
in the omni_social ecosystem.
Conforms to OMNI-CREATOR-SPEC-V1 (§2.3, §3, §4, §5.2) and STANDARD_UI_SPECIFICATION.md.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, True),
    DJANGO_SECRET_KEY=(
        str,
        "django-insecure-iyou-show-dev-key-change-in-production-8029",
    ),
    DJANGO_ALLOWED_HOSTS=(
        list,
        ["127.0.0.1", "localhost", "show.iyou.me", ".show.iyou.me", "testserver", "*"],
    ),
    SHOW_BASE_DOMAIN=(str, "show.iyou.me"),
    SHOW_DEV_PORT=(int, 8029),
    SESSION_COOKIE_NAME=(str, "show_sessionid"),
    CSRF_COOKIE_NAME=(str, "show_csrftoken"),
    IDP_BASE_PUBLIC_URL=(str, "https://iyou.me"),
    OIDC_RP_CLIENT_ID=(str, "iyou-show-satellite-client"),
    OIDC_RP_CLIENT_SECRET=(str, ""),
    OIDC_RP_SIGN_ALGO=(str, "RS256"),
)

env_file = BASE_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(str(env_file))

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
if "*" not in ALLOWED_HOSTS and "testserver" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append("testserver")

# ==============================================================================
# Ecosystem & Satellite Identity Invariants
# ==============================================================================
SATELLITE_SLUG = "show"
SATELLITE_NAME = "iyou_show"
SHOW_BASE_DOMAIN = env("SHOW_BASE_DOMAIN")
SHOW_DEV_PORT = env.int("SHOW_DEV_PORT")
SHOW_ACCENT_COLOR = "rose"
SHOW_ACCENT_HEX = "#F43F5E"

IDP_BASE_PUBLIC_URL = env("IDP_BASE_PUBLIC_URL").rstrip("/")

# Federated logout redirect & loop-safe prompt=none silent SSO defaults
IDP_LOGOUT_RETURN_URL = env.str("IDP_LOGOUT_RETURN_URL", default="/")
SSO_SILENT_ENABLED = env.bool("SSO_SILENT_ENABLED", default=True)
DEFAULT_CLAR_BASE_URL = "http://127.0.0.1:8004" if DEBUG else "https://clar.iyou.me"
CLAR_BASE_URL = (
    env("CLAR_BASE_URL", default=DEFAULT_CLAR_BASE_URL) or DEFAULT_CLAR_BASE_URL
).rstrip("/")

# ==============================================================================
# Application Definition
# ==============================================================================
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "mozilla_django_oidc",
    "apps.core",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.auth_pkce.SilentSSOMiddleware",
    "apps.core.auth_pkce.PKCEVerifierCleanupMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.show_context",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ==============================================================================
# Database (Zero-Custody: Stores only metadata, hashes, URLs)
# ==============================================================================
DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
    )
}

# ==============================================================================
# Zero-Password & Secretless PKCE OIDC Authentication
# ==============================================================================
AUTH_PASSWORD_VALIDATORS = []

AUTHENTICATION_BACKENDS = [
    "apps.core.auth_pkce.PKCEAuthenticationBackend",
    "django.contrib.auth.backends.ModelBackend",
]

OIDC_RP_CLIENT_ID = env("OIDC_RP_CLIENT_ID")
OIDC_RP_CLIENT_SECRET = env("OIDC_RP_CLIENT_SECRET")
OIDC_RP_SIGN_ALGO = env("OIDC_RP_SIGN_ALGO")

OIDC_OP_AUTHORIZATION_ENDPOINT = env(
    "OIDC_OP_AUTHORIZATION_ENDPOINT",
    default=f"{IDP_BASE_PUBLIC_URL}/openid/authorize/",
)
OIDC_OP_TOKEN_ENDPOINT = env(
    "OIDC_OP_TOKEN_ENDPOINT",
    default=f"{IDP_BASE_PUBLIC_URL}/openid/token/",
)
OIDC_OP_USER_ENDPOINT = env(
    "OIDC_OP_USER_ENDPOINT",
    default=f"{IDP_BASE_PUBLIC_URL}/openid/userinfo/",
)
OIDC_OP_JWKS_ENDPOINT = env(
    "OIDC_OP_JWKS_ENDPOINT",
    default=f"{IDP_BASE_PUBLIC_URL}/openid/jwks/",
)
OIDC_AUTHENTICATION_CALLBACK_URL = "oidc_authentication_callback"
OIDC_PKCE_VERIFIER_MAX_AGE_SECONDS = 300

# ==============================================================================
# Cookie Isolation & Security Headers
# ==============================================================================
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
raw_ssl_header = env("SECURE_PROXY_SSL_HEADER", default=None)
if raw_ssl_header:
    if isinstance(raw_ssl_header, str) and "," in raw_ssl_header:
        header, proto = raw_ssl_header.split(",", 1)
        SECURE_PROXY_SSL_HEADER = (header.strip(), proto.strip())
    elif isinstance(raw_ssl_header, (tuple, list)) and len(raw_ssl_header) == 2:
        SECURE_PROXY_SSL_HEADER = tuple(raw_ssl_header)

USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True

SESSION_COOKIE_NAME = env("SESSION_COOKIE_NAME", default="show_sessionid")
CSRF_COOKIE_NAME = env("CSRF_COOKIE_NAME", default="show_csrftoken")
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

LOGIN_URL = "/oidc/authenticate/"
LOGIN_REDIRECT_URL = "/"
LOGIN_REDIRECT_URL_FAILURE = "/"
LOGOUT_REDIRECT_URL = "/"

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "SAMEORIGIN"
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# ==============================================================================
# Internationalization
# ==============================================================================
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ==============================================================================
# Static Files & WhiteNoise Storage (Static Tailwind Rule 7)
# ==============================================================================
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
