# nebula_app/settings.py - Django main settings configuration
import os
from decouple import config
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_with_fallback(primary, fallback, default=''):
    """Read env variable with fallback name before default."""
    val = config(primary, default=None)
    if val is not None and val != '':
        return val
    val = config(fallback, default=None)
    if val is not None and val != '':
        return val
    return default


# Security settings
SECRET_KEY = config('SECRET_KEY', default='your-secret-key-here-change-in-production')
DEBUG = config('DEBUG', default=False, cast=bool)
USE_SQLITE = config('USE_SQLITE', default=False, cast=bool)
DOMAIN_NAME = config('DOMAIN_NAME', default='').strip()

# ALLOWED_HOSTS
allowed_hosts_default = 'localhost,127.0.0.1'
if DOMAIN_NAME:
    allowed_hosts_default = f'{DOMAIN_NAME},www.{DOMAIN_NAME},{allowed_hosts_default}'
ALLOWED_HOSTS = [
    host.strip()
    for host in config('ALLOWED_HOSTS', default=allowed_hosts_default).split(',')
    if host.strip()
]

if DOMAIN_NAME and DOMAIN_NAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(DOMAIN_NAME)

# В DEBUG режиме разрешаем localhost для разработки
if DEBUG:
    for dev_host in ('localhost', '127.0.0.1', '0.0.0.0'):
        if dev_host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(dev_host)

# Application definition
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'corsheaders',
    'channels',
    'django_ratelimit',
]

LOCAL_APPS = [
    'apps.core',
    'apps.rooms',
    'apps.authentication',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'nebula_app.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'nebula_app.wsgi.application'
ASGI_APPLICATION = 'nebula_app.asgi.application'

# Redis configuration
REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')

if USE_SQLITE:
    # Local standalone mode (no Docker / PostgreSQL / Redis required)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'LOCATION': 'nebula-local-cache',
        }
    }

    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels.layers.InMemoryChannelLayer',
        }
    }

    SESSION_ENGINE = 'django.contrib.sessions.backends.db'
    SILENCED_SYSTEM_CHECKS = ['django_ratelimit.E003', 'django_ratelimit.W001']
else:
    # Production / Docker mode (PostgreSQL + Redis)
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': _env_with_fallback('POSTGRES_DB', 'DB_NAME', 'nebula_db'),
            'USER': _env_with_fallback('POSTGRES_USER', 'DB_USER', 'postgres'),
            'PASSWORD': _env_with_fallback('POSTGRES_PASSWORD', 'DB_PASSWORD', ''),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
        }
    }

    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': 'channels_redis.core.RedisChannelLayer',
            'CONFIG': {
                'hosts': [REDIS_URL],
            },
        },
    }

    CACHES = {
        'default': {
            'BACKEND': 'django_redis.cache.RedisCache',
            'LOCATION': REDIS_URL,
            'OPTIONS': {
                'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            }
        }
    }

    SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
    SESSION_CACHE_ALIAS = 'default'

# Session configuration
SESSION_COOKIE_AGE = 86400  # 24 hours
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SAMESITE = 'Lax'

# Dev origins for Vite, React/Vue dev servers, and local Docker HTTP
DEV_ORIGINS = [
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://localhost:3000',
    'http://127.0.0.1:3000',
    'http://localhost:8080',
    'http://127.0.0.1:8080',
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]

# CSRF Configuration
CSRF_COOKIE_HTTPONLY = False  # Allow JavaScript to read CSRF token
CSRF_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SAMESITE = 'Lax'
CSRF_TRUSTED_ORIGINS = list(DEV_ORIGINS) if DEBUG else []

if DOMAIN_NAME:
    for origin in (
        f'https://{DOMAIN_NAME}',
        f'https://www.{DOMAIN_NAME}',
        f'http://{DOMAIN_NAME}',
    ):
        if origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

cors_env = config('CORS_ALLOWED_ORIGINS', default='').strip()
if cors_env:
    for origin in cors_env.split(','):
        origin = origin.strip()
        if origin and origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

# CORS settings
if DEBUG:
    cors_default = ','.join(DEV_ORIGINS)
else:
    if DOMAIN_NAME:
        cors_default = f'https://{DOMAIN_NAME},https://www.{DOMAIN_NAME}'
    else:
        cors_default = 'http://localhost:8080,http://127.0.0.1:8080'

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in config('CORS_ALLOWED_ORIGINS', default=cors_default).split(',')
    if origin.strip()
]

if DEBUG:
    for origin in DEV_ORIGINS:
        if origin not in CORS_ALLOWED_ORIGINS:
            CORS_ALLOWED_ORIGINS.append(origin)

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = False  # Credentials require explicit origins

# WebSocket origins for Channels
ALLOWED_HOSTS_INCLUDE_WEBSOCKET = True

if DEBUG:
    CORS_ALLOW_HEADERS = [
        'accept',
        'accept-encoding',
        'authorization',
        'content-type',
        'dnt',
        'origin',
        'user-agent',
        'x-csrftoken',
        'x-requested-with',
    ]

# REST Framework configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '1000/hour',
        'user': '3000/hour',
    },
}

# Django Ratelimit settings
RATELIMIT_USE_CACHE = 'default'
RATELIMIT_ENABLE = config('RATELIMIT_ENABLE', default=True, cast=bool)

# Logging configuration
LOGS_DIR = BASE_DIR / 'logs'
LOGS_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {name}: {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': LOGS_DIR / 'django.log',
            'formatter': 'verbose',
        } if os.access(LOGS_DIR, os.W_OK) else {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.authentication': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.rooms': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'apps.core': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

STATICFILES_DIRS = []
if (BASE_DIR / 'static').exists():
    STATICFILES_DIRS.append(BASE_DIR / 'static')

STATICFILES_FINDERS = [
    'django.contrib.staticfiles.finders.FileSystemFinder',
    'django.contrib.staticfiles.finders.AppDirectoriesFinder',
]

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_ROOT.mkdir(exist_ok=True)

# Application-specific settings
VERSION = '2.1.0'
ROOM_EXPIRY_HOURS = config('ROOM_EXPIRY_HOURS', default=24, cast=int)
MAX_PARTICIPANTS_PER_ROOM = config('MAX_PARTICIPANTS_PER_ROOM', default=12, cast=int)
SHORT_CODE_LENGTH = config('SHORT_CODE_LENGTH', default=6, cast=int)
REQUIRE_ACCESS_PASSWORD = config('REQUIRE_ACCESS_PASSWORD', default=True, cast=bool)
DEFAULT_ACCESS_PASSWORD = config('DEFAULT_ACCESS_PASSWORD', default='admin123')
DEFAULT_ADMIN_PASSWORD = config('DEFAULT_ADMIN_PASSWORD', default=DEFAULT_ACCESS_PASSWORD)
MAX_UPLOAD_MB = config('MAX_UPLOAD_MB', default=20, cast=int)

DATA_UPLOAD_MAX_MEMORY_SIZE = max(MAX_UPLOAD_MB + 5, 25) * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# WebRTC ICE / STUN / TURN / TURNS settings
STUN_URLS = config(
    'STUN_URLS',
    default='stun:stun.l.google.com:19302,stun:stun1.l.google.com:19302'
)
TURNS_URLS = config('TURNS_URLS', default='')
TURN_URLS = config('TURN_URLS', default='')
TURN_USERNAME = config('TURN_USERNAME', default='')
TURN_CREDENTIAL = config('TURN_CREDENTIAL', default='')

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Security settings for production
if not DEBUG:
    USE_X_FORWARDED_HOST = True
    USE_X_FORWARDED_PORT = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = False
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_SECONDS = 31536000
    SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=True, cast=bool)
    CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=True, cast=bool)
    SECURE_REFERRER_POLICY = 'same-origin'
