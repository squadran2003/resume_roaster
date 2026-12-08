from pathlib import Path
from datetime import timedelta
from decouple import config, Csv

from config.brand import get_brand

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = config("DJANGO_SECRET_KEY")

DEBUG = config("DEBUG", default=False, cast=bool)

ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:5173")

# Active brand (roaster | callback) — must match the frontend's VITE_BRAND.
BRAND = get_brand(config("BRAND", default="roaster"))

# Public canonical site URL (used in sitemap, robots.txt, share cards).
# Changes when the domain moves — never hardcode the domain elsewhere.
SITE_URL = config("SITE_URL", default=BRAND["default_site_url"]).rstrip("/")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "storages",
    # Local apps
    "apps.accounts",
    "apps.resumes",
    "apps.analysis",
    "apps.payments",
    "apps.jobcheck",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

ASGI_APPLICATION = "config.asgi.application"
# Not used at runtime (gunicorn+uvicorn serve ASGI); Nixpacks' Django detection requires it.
WSGI_APPLICATION = "config.wsgi.application"

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- DRF ---
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "20/hour",
        "user": "100/hour",
        "ai_endpoints": "10/hour",
        # Ghost/scam job check (apps.jobcheck)
        "job_check": "10/hour",
        "job_check_anon": "1/day",
        "job_check_poll": "300/hour",
    },
}

# Hard daily ceilings on AI job checks (cost circuit breaker, counted from the DB
# so they hold across workers and deploys). Anonymous checks have their own,
# lower ceiling so bots can't use up signed-in users' share.
JOB_CHECK_DAILY_CAP = config("JOB_CHECK_DAILY_CAP", default=500, cast=int)
JOB_CHECK_DAILY_CAP_ANON = config("JOB_CHECK_DAILY_CAP_ANON", default=100, cast=int)

# --- JWT ---
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# --- File upload limits ---
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024  # 5 MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024 + 1024  # slight overhead

# --- AI ---
AI_PROVIDER = config("AI_PROVIDER", default="openai")  # "claude" or "openai"
ANTHROPIC_API_KEY = config("ANTHROPIC_API_KEY", default="")
ANTHROPIC_MODEL = config("ANTHROPIC_MODEL", default="claude-sonnet-4-6")
OPENAI_API_KEY = config("OPENAI_API_KEY", default="")
OPENAI_MODEL = config("OPENAI_MODEL", default="gpt-4o")

# --- Feature flags ---
PAYMENTS_ENABLED = config("PAYMENTS_ENABLED", default=False, cast=bool)
FREE_DAILY_ANALYSIS_LIMIT = config("FREE_DAILY_ANALYSIS_LIMIT", default=3, cast=int)
# Ghost/scam job detection. Off until the domain move has settled; staff can
# always use it (see apps.accounts.permissions.GhostJobsFeature).
GHOST_JOBS_ENABLED = config("GHOST_JOBS_ENABLED", default=False, cast=bool)

# --- Frontend origin (used for Stripe redirect URLs) ---
FRONTEND_ORIGIN = config("FRONTEND_ORIGIN", default="http://localhost:5173")

# --- Stripe ---
STRIPE_SECRET_KEY = config("STRIPE_SECRET_KEY", default="")
STRIPE_PUBLISHABLE_KEY = config("STRIPE_PUBLISHABLE_KEY", default="")
STRIPE_WEBHOOK_SECRET = config("STRIPE_WEBHOOK_SECRET", default="")
STRIPE_UPLOAD_PRICE_USD = config("STRIPE_UPLOAD_PRICE_USD", default="2.00")
STRIPE_CURRENCY = config("STRIPE_CURRENCY", default="usd")

# Credit packs: list of (credits, price_in_cents, label)
CREDIT_PACKS = [
    {"credits": 3, "price_cents": 900, "label": "Starter — 3 credits"},
    {"credits": 10, "price_cents": 2000, "label": "Popular — 10 credits"},
    {"credits": 25, "price_cents": 4000, "label": "Power — 25 credits"},
]

# --- Cloudflare Turnstile ---
CLOUDFLARE_TURNSTILE_SITE_KEY = config("CLOUD_FLARE_SITE_KEY", default="")
CLOUDFLARE_TURNSTILE_SECRET_KEY = config("CLOUD_FLARE_SECRET_KEY", default="")

# --- Google OAuth ---
GOOGLE_OAUTH_CLIENT_ID = config("GOOGLE_OAUTH_CLIENT_ID", default="")

# --- Celery ---
CELERY_BROKER_URL = config("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = config("REDIS_URL", default="redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"
