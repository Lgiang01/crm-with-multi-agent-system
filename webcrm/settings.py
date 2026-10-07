import os
import sys
from pathlib import Path
from datetime import datetime as dt
from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _

from crm.settings import *          # NOQA
from common.settings import *       # NOQA
from tasks.settings import *        # NOQA
from voip.settings import *         # NOQA
from .datetime_settings import *    # NOQA

# ---- Django settings ---- #

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
# To get new value of key use code:
# from django.core.management.utils import get_random_secret_key
# print(get_random_secret_key())
SECRET_KEY = 'j1c=6$s-dh#$ywt@(q4cm=j&0c*!0x!e-qm6k1%yoliec(15tn'

# Add your hosts to the list.
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver', 'host.docker.internal', '172.17.0.1']

# Database
# Fail-closed PostgreSQL configuration with explicit fallback to SQLite only when NO PostgreSQL environment variables exist.
postgres_vars = {
    'NAME': os.environ.get('POSTGRES_DB'),
    'USER': os.environ.get('POSTGRES_USER'),
    'PASSWORD': os.environ.get('POSTGRES_PASSWORD'),
    'HOST': os.environ.get('POSTGRES_HOST'),
    'PORT': os.environ.get('POSTGRES_PORT'),
}
migration_target = os.environ.get('MIGRATION_TARGET', '').lower()

has_any_pg_var = any(postgres_vars.values()) or migration_target == 'postgresql'

if has_any_pg_var:
    missing_vars = [k for k, v in postgres_vars.items() if not v]
    if missing_vars:
        raise ImproperlyConfigured(
            f"Fail-closed database configuration: PostgreSQL configuration is incomplete. "
            f"Missing required environment variables: {', '.join(f'POSTGRES_{k}' for k in missing_vars)}"
        )
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': postgres_vars['NAME'],
            'USER': postgres_vars['USER'],
            'PASSWORD': postgres_vars['PASSWORD'],
            'HOST': postgres_vars['HOST'],
            'PORT': postgres_vars['PORT'],
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'crm_db',
        }
    }

# Migration fence settings
MIGRATION_FENCE_ENABLED = os.environ.get('MIGRATION_FENCE_ENABLED', 'false').lower() in ('true', '1', 'yes')
FENCE_INGRESS_LOG = BASE_DIR / 'media' / 'migration_evidence' / 'fence_ingress.log'
INGRESS_SPOOL_DIR = BASE_DIR / 'media' / 'ingress_spool'

EMAIL_HOST = '<specify host>'   # 'smtp.example.com'
EMAIL_HOST_PASSWORD = '<specify password>'
EMAIL_HOST_USER = 'crm@example.com'
EMAIL_PORT = 587
EMAIL_SUBJECT_PREFIX = 'CRM: '
EMAIL_USE_TLS = True

SERVER_EMAIL = 'test@example.com'
DEFAULT_FROM_EMAIL = 'test@example.com'

ADMINS = [("<Admin1>", "<admin1_box@example.com>")]   # specify admin

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

FORMS_URLFIELD_ASSUME_HTTPS = True

# Internationalization
LANGUAGE_CODE = 'vi'
LANGUAGES = [
    ('vi', _('Vietnamese')),
    ('en', _('English')),
    ('ar', _('Arabic')),
    ('cs', _('Czech')),
    ('de', _('German')),
    ('el', _('Greek')),
    ('es', _('Spanish')),
    ('fr', _('French')),
    ('he', _('Hebrew')),
    ('hi', _('Hindi')),
    ('id', _('Indonesian')),
    ('it', _('Italian')),
    ('ja', _('Japanese')),
    ('ko', _('Korean')),
    ('nl', _('Nederlands')),
    ('pl', _('Polish')),
    ('pt-br', _('Portuguese')),    # pt_BR
    ('ro', _('Romanian')),
    ('ru', _('Russian')),
    ('tr', _('Turkish')),
    ('uk', _('Ukrainian')),
    ('zh-hans', _('Chinese')),
]

TIME_ZONE = 'Asia/Ho_Chi_Minh'   # specify your time zone

USE_I18N = True

USE_TZ = True

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

LOGIN_URL = '/admin/login/'

# Application definition
INSTALLED_APPS = [
    'django.contrib.sites',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'crm.apps.CrmConfig',
    'massmail.apps.MassmailConfig',
    'analytics.apps.AnalyticsConfig',
    'help',
    'tasks.apps.TasksConfig',
    'chat.apps.ChatConfig',
    'voip',
    'common.apps.CommonConfig',
    'settings',
    'quality',
    'agent_runtime',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'common.utils.fence.MigrationFenceMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'common.utils.admin_redirect_middleware.AdminRedirectMiddleware',
    'common.utils.usermiddleware.UserMiddleware'
]

ROOT_URLCONF = 'webcrm.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'webcrm.wsgi.application'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'
    }
]

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'static'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

FIXTURE_DIRS = ['tests/fixtures']

MESSAGE_STORAGE = 'django.contrib.messages.storage.session.SessionStorage'

SITE_ID = 1

SECURE_HSTS_SECONDS = 0  # set to 31536000 for the production server
# Set all the following to True for the production server
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
SECURE_HSTS_PRELOAD = False
X_FRAME_OPTIONS = "SAMEORIGIN"

# ---- CRM settings ---- #

# For more security, replace the url prefixes
# with your own unique value.
SECRET_CRM_PREFIX = '123/'
SECRET_ADMIN_PREFIX = '456-admin/'
SECRET_LOGIN_PREFIX = '789-login/'
LOGIN_REDIRECT_URL = f'/{SECRET_CRM_PREFIX}'

# Please specify the IP address and hostname of your CRM
# to avoid importing emails sent from your CRM.
CRM_IP = "127.0.0.1"
CRM_HOST = "my_crm_host_name"

CRM_REPLY_TO = ["'Do not reply' <crm@example.com>"]

# List of addresses to which users are not allowed to send mail.
NOT_ALLOWED_EMAILS = []

# List of applications on the main page and in the left sidebar.
APP_ON_INDEX_PAGE = [
    'tasks', 'crm', 'analytics',
    'massmail', 'common', 'settings'
]
MODEL_ON_INDEX_PAGE = {
    'tasks': {
        'app_model_list': ['Task', 'Memo']
    },
    'crm': {
        'app_model_list': [
            'Request', 'Deal', 'Lead', 'Company',
            'CrmEmail', 'Payment', 'Shipment'
        ]
    },
    'analytics': {
        'app_model_list': [
            'IncomeStat', 'RequestStat'
        ]
    },
    'massmail': {
        'app_model_list': [
            'MailingOut', 'EmlMessage'
        ]
    },
    'common': {
        'app_model_list': [
            'UserProfile', 'Reminder'
        ]
    },
    'settings': {
        'app_model_list': [
            'PublicEmailDomain', 'StopPhrase'
        ]
    }
}

# Country VAT value
VAT = 0    # %

# 2-Step Verification Credentials for Google Accounts.
#  OAuth 2.0
CLIENT_ID = ''
CLIENT_SECRET = ''
OAUTH2_DATA = {
    'smtp.gmail.com': {
        'scope': "https://mail.google.com/",
        'accounts_base_url': 'https://accounts.google.com',
        'auth_command': 'o/oauth2/auth',
        'token_command': 'o/oauth2/token',
    }
}
# Hardcoded dummy redirect URI for non-web apps.
REDIRECT_URI = ''

# Credentials for Google reCAPTCHA.
GOOGLE_RECAPTCHA_SITE_KEY = ''
GOOGLE_RECAPTCHA_SECRET_KEY = ''

GEOIP = False
GEOIP_PATH = MEDIA_ROOT / 'geodb'

# For user profile list
SHOW_USER_CURRENT_TIME_ZONE = False

NO_NAME_STR = _('Untitled')

# For automated getting currency exchange rate
LOAD_EXCHANGE_RATE = False
LOADING_EXCHANGE_RATE_TIME = "6:30"
LOAD_RATE_BACKEND = ""  # "crm.backends.<specify_backend>.<specify_class>"

# Ability to mark payments through a representation
MARK_PAYMENTS_THROUGH_REP = False

# Site headers
SITE_TITLE = _('CRM')
ADMIN_HEADER = _('ADMIN')
ADMIN_TITLE = _('CRM Admin')
INDEX_TITLE = _('Main Menu')

# Allow mailing
MAILING = True

# Name prefixes to be processed in full names. Rewrite or supplement if necessary.
NAME_PREFIXES = [
    "Mr.", "Mrs.", "Ms.", "Miss", "Mx.", "Dr.", "Prof.", "Eng.", "Md.",
    "PhD", "Ph.D.", "Rev.", "Fr.", "Sr.", "Sra.", "Sir", "Lady", "Hon.",
    "Capt.", "Col.", "Lt.", "Maj.", "Gen.", "Judge", "Mister", "Mme.", "Mlle."
]

# Using external help pages or built-in help (deprecated).
WEB_HELP = True

# This is copyright information. Please don't change it!
COPYRIGHT_STRING = f"Django-CRM. Copyright (c) {dt.now().year}"
PROJECT_NAME = "Django-CRM"
PROJECT_SITE = "https://github.com/NotJimmy97/crm-with-multi-agent-system"


TESTING = sys.argv[1:2] == ['test'] or any('pytest' in arg for arg in sys.argv) or 'pytest' in sys.modules
if TESTING:
    SECURE_SSL_REDIRECT = False
    LANGUAGE_CODE = 'vi'
    LANGUAGES = [('vi', ''), ('en', ''), ('uk', '')]

# Phase 02: Service Parity Feature Flag (1-second rollback)
CRM_DOMAIN_SERVICES_ENABLED = False

# Phase 03: Django Control Plane Feature Flag & Kill Switch (< 1-second rollback)
CONTROL_PLANE_ENABLED = True

# Phase 04: AI Reasoning Sidecar & Transport Security (Sub-second Kill Switch)
SIDECAR_ENABLED = os.environ.get("SIDECAR_ENABLED", "True").lower() in ("true", "1", "yes")
SIDECAR_BASE_URL = os.environ.get("SIDECAR_BASE_URL", "http://127.0.0.1:8001")
SIDECAR_WORKER_PRIVATE_KEY_PATH = os.environ.get(
    "SIDECAR_WORKER_PRIVATE_KEY_PATH",
    str(BASE_DIR / "sidecar" / "keys" / "worker_ed25519.pem"),
)

# Phase 05: Governance Cockpit Feature Flag & Sub-second Kill Switch (< 10ms rollback)
FEATURE_FLAG_GOVERNANCE_COCKPIT = os.environ.get(
    "FEATURE_FLAG_GOVERNANCE_COCKPIT", "True"
).lower() in ("true", "1", "yes")


