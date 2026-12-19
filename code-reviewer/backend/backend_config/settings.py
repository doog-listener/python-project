"""
Django settings for the AI Code Reviewer project.

WHAT THIS FILE DOES (in plain English):
This is the "control panel" of the whole Django project. It tells Django:
  - which apps are installed (accounts, review, api, etc.)
  - how to connect to the database (SQLite for dev, PostgreSQL for production)
  - how authentication works (JWT tokens via djangorestframework-simplejwt)
  - where static files (CSS/JS) and templates (HTML) live
  - security settings (CORS, CSRF, allowed hosts)
  - logging configuration

Almost every value that could change between developer machines / servers
(secret key, debug flag, database credentials, AI API keys) is read from
environment variables using python-decouple, so nothing sensitive is
hard-coded in the source code (12-factor app principle).
"""

from datetime import timedelta
from pathlib import Path

from decouple import config, Csv
from django.core.exceptions import ImproperlyConfigured

# BASE_DIR points to the "backend" folder (where manage.py lives).
BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# CORE SECURITY SETTINGS
# ---------------------------------------------------------------------------
# DEBUG defaults to False so an omitted environment setting cannot expose
# detailed error pages. Set DEBUG=True explicitly only for local development.
DEBUG = config("DEBUG", default=False, cast=bool)

# SECRET_KEY signs sessions, cookies, and JWTs. Never use a known fallback:
# fail at startup if the deployment has not supplied a unique key.
SECRET_KEY = config("SECRET_KEY", default="").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY is required. Generate a unique value and set it in the environment."
    )

# Comma separated list of domains allowed to serve this app, e.g.
# ALLOWED_HOSTS=localhost,127.0.0.1,myapp.com
ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

# ---------------------------------------------------------------------------
# INSTALLED APPS
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party apps
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # lets us "log out" by blacklisting tokens
    "corsheaders",
    "django_filters",
    "drf_yasg",  # Swagger / OpenAPI documentation UI

    # Our own apps
    "accounts",
    "review",
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",       # must be high up, before CommonMiddleware
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "backend_config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Global templates folder (login.html, dashboard.html, etc.)
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "backend_config.wsgi.application"
ASGI_APPLICATION = "backend_config.asgi.application"

# ---------------------------------------------------------------------------
# DATABASE
# ---------------------------------------------------------------------------
# By default we use SQLite (a single file database) which is perfect for
# development because it needs zero setup.
#
# For production, set USE_POSTGRES=True in your .env and fill in the
# POSTGRES_* variables -- Django will then talk to a real PostgreSQL server.
if config("USE_POSTGRES", default=False, cast=bool):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": config("POSTGRES_DB", default="code_reviewer"),
            "USER": config("POSTGRES_USER", default="postgres"),
            "PASSWORD": config("POSTGRES_PASSWORD"),
            "HOST": config("POSTGRES_HOST", default="localhost"),
            "PORT": config("POSTGRES_PORT", default="5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

# ---------------------------------------------------------------------------
# CUSTOM USER MODEL
# ---------------------------------------------------------------------------
# We use our own User model (accounts.User) instead of Django's default,
# so we can add extra fields (bio, avatar, favorite language) later without
# painful migrations.
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# INTERNATIONALIZATION
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# STATIC & MEDIA FILES
# ---------------------------------------------------------------------------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"  # used by `collectstatic` in production

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"  # user-uploaded files (avatars, PDF reports)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# DJANGO REST FRAMEWORK
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    # Every request must prove who it is using a JWT access token,
    # EXCEPT views that explicitly say AllowAny (like signup/login).
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 10,
    # Rate limiting so nobody can hammer the AI endpoint and burn your API budget.
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.ScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "review": "10/min",   # code review endpoint: 10 requests per minute per user
        "auth": "20/min",     # signup/login endpoint
    },
    "EXCEPTION_HANDLER": "api.exceptions.custom_exception_handler",
}

# ---------------------------------------------------------------------------
# JWT (JSON Web Token) SETTINGS
# ---------------------------------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# ---------------------------------------------------------------------------
# CORS (Cross-Origin Resource Sharing)
# ---------------------------------------------------------------------------
# Allows the frontend (even if served from a different port/domain) to call
# our API. In production, list only your real frontend domain(s).
CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    default="http://localhost:8000,http://127.0.0.1:8000",
    cast=Csv(),
)
CORS_ALLOW_CREDENTIALS = True

# ---------------------------------------------------------------------------
# AI PROVIDER CONFIGURATION
# ---------------------------------------------------------------------------
# Which AI backend to use: "openai" or "gemini".
AI_PROVIDER = config("AI_PROVIDER", default="gemini")
OPENAI_API_KEY = config("OPENAI_API_KEY", default="")
OPENAI_MODEL = config("OPENAI_MODEL", default="gpt-4o-mini")
GEMINI_API_KEY = config("GEMINI_API_KEY", default="")
GEMINI_MODEL = config("GEMINI_MODEL", default="gemini-2.0-flash")

# ---------------------------------------------------------------------------
# SECURITY HARDENING (mostly relevant when DEBUG=False in production)
# ---------------------------------------------------------------------------
if not DEBUG:
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# ---------------------------------------------------------------------------
# LOGGING
# ---------------------------------------------------------------------------
# Every important event (AI calls, errors, auth attempts) is written both to
# the console and to logs/app.log so you can debug production issues.
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": LOGS_DIR / "app.log",
            "maxBytes": 5 * 1024 * 1024,  # 5 MB per file
            "backupCount": 5,
            "formatter": "verbose",
        },
    },
    "root": {"handlers": ["console", "file"], "level": "INFO"},
    "loggers": {
        "django": {"handlers": ["console", "file"], "level": "INFO", "propagate": False},
        "review": {"handlers": ["console", "file"], "level": "DEBUG", "propagate": False},
        "accounts": {"handlers": ["console", "file"], "level": "DEBUG", "propagate": False},
    },
}
