"""
Configuración principal de AlquilaLima.

Lee la configuración de variables de entorno (archivo .env en desarrollo,
panel del proveedor en producción). Variables clave:

  SECRET_KEY, DEBUG, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, DATABASE_URL,
  YAPE_NUMERO, YAPE_NOMBRE, CRON_TOKEN, DIAS_ACTIVOS,
  S3_ENDPOINT_URL + claves (opcional, Cloudflare R2 para fotos/vouchers).
"""
import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# Carga .env solo si existe y si python-dotenv está instalado (desarrollo).
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / '.env')
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Seguridad
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-inseguro-solo-para-desarrollo-local-cambia-esto',
)

# ¿Estamos en local? (sin DATABASE_URL o con SQLite local)
URL_BASE_DATOS = os.environ.get('DATABASE_URL', '').strip()
ES_BASE_LOCAL = (
    not URL_BASE_DATOS
    or URL_BASE_DATOS.startswith('sqlite')
    or URL_BASE_DATOS.startswith('file:')
)

# En local (base SQLite) DEBUG por defecto en True; en despliegue, False.
DEBUG = os.environ.get(
    'DEBUG', str(ES_BASE_LOCAL)
).lower() in ('1', 'true', 'yes')

ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get(
        'ALLOWED_HOSTS', 'localhost,127.0.0.1,testserver'
    ).split(',') if h.strip()
]

CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
    if o.strip()
]

# Endurecimiento de seguridad SOLO en producción (Render/Railway sirven
# HTTPS y envían X-Forwarded-Proto; en local con DEBUG no aplica).
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # 30 días
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

# ---------------------------------------------------------------------------
# Aplicaciones
# ---------------------------------------------------------------------------
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # WhiteNoise sirve los archivos estáticos (CSS/JS) sin NGINX ni CDN.
    'whitenoise.runserver_nostatic',
    # Apps del proyecto
    'core',
    'accounts',
    'properties',
    'payments',
    'notifications',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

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
                # Datos globales para las plantillas (número Yape, campana...)
                'core.context_processors.plataforma',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------
# Local: SQLite. Producción: Postgres (Render/Railway/Neon) vía DATABASE_URL.
# (URL_BASE_DATOS y ES_BASE_LOCAL están definidas en la sección de seguridad.)
if URL_BASE_DATOS and not ES_BASE_LOCAL:
    # CONN_HEALTH_CHECKS: el compute de Neon se pausa tras inactividad,
    # así que Django comprueba que la conexión siga viva antes de cada
    # consulta y la reabre si el servidor la cerró (evita errores 500
    # intermitentes con la base gratuita).
    DATABASES = {
        'default': dj_database_url.parse(
            URL_BASE_DATOS, conn_max_age=600, conn_health_checks=True
        )
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# ---------------------------------------------------------------------------
# Autenticación
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = 'accounts.Usuario'
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'core:home'
LOGOUT_REDIRECT_URL = 'core:home'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ---------------------------------------------------------------------------
# Internacionalización (español, hora de Lima)
# ---------------------------------------------------------------------------
LANGUAGE_CODE = 'es'
TIME_ZONE = 'America/Lima'
USE_I18N = True
USE_TZ = True

# ---------------------------------------------------------------------------
# Archivos estáticos (WhiteNoise) y multimedia
# ---------------------------------------------------------------------------
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        # Comprime CSS/JS en el despliegue; no requiere servidor externo.
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Media en la nube (opcional: Cloudflare R2 o cualquier S3 compatible).
# Si defines S3_ENDPOINT_URL, las fotos y vouchers se guardan en la nube;
# si no, se guardan en disco local (en Render/Railway gratis el disco es
# efímero: configúralo para no perder las imágenes).
S3_ENDPOINT_URL = os.environ.get('S3_ENDPOINT_URL', '')
if S3_ENDPOINT_URL:
    INSTALLED_APPS.append('storages')
    STORAGES['default'] = {'BACKEND': 'storages.backends.s3.S3boto3Storage'}
    AWS_ACCESS_KEY_ID = os.environ.get('S3_ACCESS_KEY_ID', '')
    AWS_SECRET_ACCESS_KEY = os.environ.get('S3_SECRET_ACCESS_KEY', '')
    AWS_STORAGE_BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', '')
    AWS_S3_ENDPOINT_URL = S3_ENDPOINT_URL
    AWS_S3_CUSTOM_DOMAIN = os.environ.get('S3_CUSTOM_DOMAIN', '')
    AWS_LOCATION = 'media'
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = False
    AWS_S3_FILE_OVERWRITE = False

# Subida de archivos: límite práctico por imagen 5 MB (validado en forms).
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# ---------------------------------------------------------------------------
# Reglas de negocio de la plataforma
# ---------------------------------------------------------------------------
YAPE_NUMERO = os.environ.get('YAPE_NUMERO', '+51 999 888 777')
YAPE_NOMBRE = os.environ.get('YAPE_NOMBRE', 'AlquilaLima')

# Días que queda activa una publicación tras verificar el pago (PDF: 15).
DIAS_ACTIVOS = int(os.environ.get('DIAS_ACTIVOS', '15'))

# Token secreto que protege /cron/expirar/ (lo llama cron-job.org o similar).
CRON_TOKEN = os.environ.get('CRON_TOKEN', 'token-cron-cambiar')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
