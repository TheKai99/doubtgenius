# project/settings.py
# Main configuration file for the entire Django project

from pathlib import Path
import os
from dotenv import load_dotenv

# Load variables from .env file into the environment
load_dotenv()

# Root directory of the project (the GANESHA/ folder)
BASE_DIR = Path(__file__).resolve().parent.parent

# Secret key — keep this private in production
SECRET_KEY = 'django-insecure-change-this-in-production'

# True during development — always False in production
DEBUG = True

ALLOWED_HOSTS = ['*']

# ── Apps ──────────────────────────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'app',   # our single app — all features live here
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'project.urls'

# ── Templates ─────────────────────────────────────────
# Tells Django to look in the root-level /templates folder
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

WSGI_APPLICATION = 'project.wsgi.application'

# ── Database ──────────────────────────────────────────
# Using SQLite — already exists in your project
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# ── Password Validators ───────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ── Localisation ──────────────────────────────────────
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'   # IST — change if needed
USE_I18N = True
USE_TZ = True

# ── Static Files (CSS, JS, images) ───────────────────
# Django will look inside /static folder for your files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# ── Media Files (user uploads) ────────────────────────
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# ── Default Primary Key ───────────────────────────────
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ── AI Keys (loaded from .env file) ──────────────────
# Never hardcode API keys — always use .env
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')

# ── Login/Logout Redirects ────────────────────────────
LOGIN_URL = '/users/login/'
LOGIN_REDIRECT_URL = '/dashboard/'
LOGOUT_REDIRECT_URL = '/'

# ── Render / Production settings ─────────────────────
import dj_database_url

# Allow Render's domain
ALLOWED_HOSTS = ['*']

# WhiteNoise serves static files in production
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Database — uses PostgreSQL on Render, SQLite locally
DATABASES = {
    'default': dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600
    )
}