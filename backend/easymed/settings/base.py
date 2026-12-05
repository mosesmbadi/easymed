from pathlib import Path
from datetime import timedelta
from decouple import config
import os
from dotenv import load_dotenv
from celery.schedules import crontab
from celery.schedules import schedule


load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
# This is where the sqlite database will be
PROJECT_DIR = Path(__file__).resolve().parent.parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config('SECRET_KEY')

DEBUG = True

ALLOWED_HOSTS = ["*"]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    #third party apps
    'rest_framework',
    'drf_spectacular',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'weasyprint',
    'django_filters',
    'corsheaders',
    'channels',
    'django_extensions',
    'django_celery_beat',
    'django_prometheus',

    # user apps
    'authperms.apps.AuthpermsConfig',
    'customuser.apps.CustomuserConfig',
    'patient.apps.PatientConfig',
    'pharmacy.apps.PharmacyConfig',
    'inventory.apps.InventoryConfig',
    'laboratory.apps.LaboratoryConfig',
    'receptions.apps.ReceptionsConfig',
    'billing.apps.BillingConfig',
    'announcement.apps.AnnouncementConfig',
    'inpatient.apps.InpatientConfig',
    'company',
    'reports',
    'roby',
    'notifications.apps.NotificationsConfig',
]

MIDDLEWARE = [
    'django_prometheus.middleware.PrometheusBeforeMiddleware',
    'django.middleware.security.SecurityMiddleware',
    # Serves collected static files (admin, Swagger) whatever DEBUG is.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'company.facility.FacilityModuleMiddleware',
    'django_prometheus.middleware.PrometheusAfterMiddleware',
]

ROOT_URLCONF = 'easymed.urls'


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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


WSGI_APPLICATION = 'easymed.wsgi.application'
ASGI_APPLICATION = 'easymed.asgi.application'


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Africa/Nairobi'

USE_I18N = True

USE_TZ = True


# Currency / Money formatting (deployment-configurable)
# Example:
#   CURRENCY_CODE=UGX
#   CURRENCY_SYMBOL=USh
#   CURRENCY_FRACTION_DIGITS=0
EASYMED_CURRENCY_CODE = config('CURRENCY_CODE', default='KES')
EASYMED_CURRENCY_SYMBOL = config('CURRENCY_SYMBOL', default='')
EASYMED_CURRENCY_FRACTION_DIGITS = config('CURRENCY_FRACTION_DIGITS', default=2, cast=int)



STATIC_URL = '/static/'
MEDIA_URL = '/images/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
    BASE_DIR / 'frontend/build/static' #Unnecessary if you just need Backend Setup for Image Upload. It's just to Load React Project Static Files
]

MEDIA_ROOT = BASE_DIR / 'static/images'
STATIC_ROOT = BASE_DIR / 'staticfiles'


STATICFILES_FINDERS = (
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
)


# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
        ],

    "DEFAULT_AUTHENTICATION_CLASSES": [  
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",

    "EXCEPTION_HANDLER": "utils.exceptions.api_exception_handler",
}

# CORS Configuration
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://192.168.100.46:3000",
]
CORS_ALLOW_CREDENTIALS = True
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

SESSION_COOKIE_AGE = 30000
AUTH_USER_MODEL = 'customuser.CustomUser'
AUTHENTICATION_BACKENDS = ['authperms.backends.AuthpermsBackend']
PASSWORD_RESET_TIMEOUT = 600

SPECTACULAR_SETTINGS = {
    "TITLE": "EasyMed HMIS",
    "DESCRIPTION": "EasyMed Endpoints",
    "VERSION": "1.0.0",
    'SWAGGER_UI_SETTINGS': {
        'docExpansion': 'none',  # This collapses the operations by default
    },

}


SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),       # Short-lived; client must use refresh token to get a new one
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),          # User stays logged in for up to 7 days without re-authenticating
    'ROTATE_REFRESH_TOKENS': True,                        # Issue a new refresh token on every refresh (reduces replay risk)
    'BLACKLIST_AFTER_ROTATION': True,                     # Invalidate old refresh tokens after rotation
    'SLIDING_TOKEN_REFRESH_LIFETIME': timedelta(days=7),
    'SLIDING_TOKEN_LIFETIME': timedelta(minutes=30),
    'SLIDING_TOKEN_REFRESH_LIFETIME_GRACE_PERIOD': timedelta(days=2),
    'SLIDING_TOKEN_REFRESH_SCOPE': None,
    'SLIDING_TOKEN_TYPES': {'access': 'a', 'refresh': 'r'},
    'TOKEN_OBTAIN_SERIALIZER': 'customuser.serializers.CustomTokenObtainPairSerializer',
}

# emails
EMAIL_BACKEND =config("EMAIL_BACKEND", cast=str)
EMAIL_HOST = config("EMAIL_HOST", cast=str)
EMAIL_PORT = config("EMAIL_PORT", cast=int)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config("EMAIL_HOST_USER", cast=str)
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", cast=str)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", cast=str)


# ---------------------------------------------------------------------------
# Outside services. Each is off until its settings are filled in, and none of
# them blocks the work it follows: a sale stands without eTIMS, a cashier can
# still take M-Pesa by reference number, and results print without a message.
# ---------------------------------------------------------------------------

# KRA eTIMS (OSCU). The KRA PIN falls back to the facility profile's.
ETIMS_ENABLED = config('ETIMS_ENABLED', default=False, cast=bool)
ETIMS_BASE_URL = config('ETIMS_BASE_URL', default='')
ETIMS_PIN = config('ETIMS_PIN', default='')
ETIMS_BRANCH_ID = config('ETIMS_BRANCH_ID', default='00')
ETIMS_DEVICE_SERIAL = config('ETIMS_DEVICE_SERIAL', default='')
ETIMS_CMC_KEY = config('ETIMS_CMC_KEY', default='')

# M-Pesa Daraja STK push. MPESA_CALLBACK_URL is this backend's public address;
# the token in it is what tells a real Safaricom callback from a forged one.
MPESA_ENABLED = config('MPESA_ENABLED', default=False, cast=bool)
MPESA_ENVIRONMENT = config('MPESA_ENVIRONMENT', default='sandbox')
MPESA_CONSUMER_KEY = config('MPESA_CONSUMER_KEY', default='')
MPESA_CONSUMER_SECRET = config('MPESA_CONSUMER_SECRET', default='')
MPESA_SHORTCODE = config('MPESA_SHORTCODE', default='')
MPESA_PASSKEY = config('MPESA_PASSKEY', default='')
MPESA_TRANSACTION_TYPE = config('MPESA_TRANSACTION_TYPE', default='CustomerPayBillOnline')
MPESA_CALLBACK_URL = config('MPESA_CALLBACK_URL', default='')
MPESA_CALLBACK_TOKEN = config('MPESA_CALLBACK_TOKEN', default='')
# The finance sub-account M-Pesa money lands in; the first M-Pesa one if unset.
MPESA_SUB_ACCOUNT_ID = config('MPESA_SUB_ACCOUNT_ID', default=None, cast=lambda v: int(v) if v else None)

# Messages to patients and referring facilities. SMS via Africa's Talking,
# WhatsApp via the Meta Cloud API; email uses the settings above.
SMS_ENABLED = config('SMS_ENABLED', default=False, cast=bool)
AFRICASTALKING_USERNAME = config('AFRICASTALKING_USERNAME', default='')
AFRICASTALKING_API_KEY = config('AFRICASTALKING_API_KEY', default='')
AFRICASTALKING_SENDER_ID = config('AFRICASTALKING_SENDER_ID', default='')
WHATSAPP_ENABLED = config('WHATSAPP_ENABLED', default=False, cast=bool)
WHATSAPP_TOKEN = config('WHATSAPP_TOKEN', default='')
WHATSAPP_PHONE_NUMBER_ID = config('WHATSAPP_PHONE_NUMBER_ID', default='')
RESULTS_EMAIL_ENABLED = config('RESULTS_EMAIL_ENABLED', default=False, cast=bool)



CELERY_BROKER_URL = config('CELERY_BROKER_URL', 'redis://redis:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')
CELERY_ACCEPT_CONTENT = ['application/json']
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TASK_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Africa/Nairobi'
# If true == sync mode, if False == async mode
CELERY_TASK_ALWAYS_EAGER = False
# Retry connecting to broker on startup instead of raising an error immediately
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

CHANNELS_ROUTING = 'easymed.asgi.application'
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            # A URL so a stack sharing a Redis server can use its own DB index
            # (the demo uses /1) and not receive another deployment's messages.
            'hosts': [config('CHANNEL_LAYERS_REDIS_URL', 'redis://redis:6379/0')],
        },
    },
}


CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"

CELERY_BEAT_SCHEDULE = {
    "check_inventory_reorder_levels": {
    "task": "inventory.tasks.check_inventory_reorder_levels",
    "schedule": crontab(minute='*/600'),
    },

    # Replaces the old inventory_garbage_collection, which deleted zero-quantity
    # rows and destroyed their history. Expired stock is now written off with a
    # valued ledger entry instead.
    "write_off_expired_stock": {
        "task": "inventory.tasks.write_off_expired_stock",
        "schedule": crontab(hour=1, minute=0),
    },
    "expire_stale_stock_reservations": {
        "task": "inventory.tasks.expire_stale_reservations",
        "schedule": crontab(minute='*/30'),
    },
    # Balances are a cache of the ledger. Any drift here means something wrote
    # stock outside the service layer, which we want to hear about.
    "reconcile_stock_balances": {
        "task": "inventory.tasks.reconcile_stock_balances",
        "schedule": crontab(hour=2, minute=0),
    },
    "check-medication-notifications": {
        "task": "inpatient.tasks.check_medication_notifications",
        'schedule': crontab(minute='*/60'),
    },
    # Catch-up for the outside services, for anything queued while the broker
    # was down or the service was unreachable.
    "send-queued-messages": {
        "task": "notifications.tasks.send_queued_messages",
        "schedule": crontab(minute='*/10'),
    },
    "resend-unsent-etims": {
        "task": "billing.tasks.resend_unsent_etims",
        "schedule": crontab(minute=15),
    },
}


''' You need to have the environemnt variables defined in your .env
'''
DATABASES = {
    "default":{
        "ENGINE": config("DB_ENGINE"),
        "NAME": config("POSTGRES_DB"),
        "USER": config("POSTGRES_USER"),
        "PASSWORD": config("POSTGRES_PASSWORD"),
        "HOST": config("POSTGRES_HOST"),
        "PORT": config("POSTGRES_PORT"),
    }
}

# For some reason, docker is not able to differentiate db configs 
# '''
# # DATABASES = {
# #     'default': {
# #         'ENGINE': 'django.db.backends.sqlite3',
# #         'NAME': BASE_DIR / 'db.sqlite3',
# #     }
# # }

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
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
            'formatter': 'simple',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'roby': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

