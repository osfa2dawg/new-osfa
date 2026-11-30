"""
Settings used only by the test suites (Python and JS).

Imports the real project settings and overrides the pieces that must never be
touched by tests: the database (in-memory SQLite instead of the MySQL server),
media storage (a throwaway temp dir), and static storage (no manifest needed).
"""
import os
import tempfile

os.environ.setdefault("DJANGO_DEBUG", "True")

from new_osfa.settings import *  # noqa: E402,F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

MEDIA_ROOT = tempfile.mkdtemp(prefix="osfa-test-media-")

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# Hashing real passwords is slow and pointless in tests.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
