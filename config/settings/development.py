from .base import *  # noqa: F403

DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "0.0.0.0", "web"]
CSRF_TRUSTED_ORIGINS = ["http://localhost", "http://127.0.0.1"]
