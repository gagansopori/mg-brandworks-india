import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REQUIRED_IN_PRODUCTION = (
    'SECRET_KEY', 'MAIL_SERVER', 'MAIL_USERNAME', 'MAIL_PASSWORD', 'MAIL_DEFAULT_SENDER',
    'TURNSTILE_SITE_KEY', 'TURNSTILE_SECRET_KEY',
)


class ConfigError(RuntimeError):
    pass


def _is_true(name, default='false'):
    return os.environ.get(name, default).strip().lower() in ('1', 'true', 'yes')


class ApplicationConfig:
    """Reads settings from environment variables (or a local .env file)."""

    @property
    def flask_config(self):
        env = os.environ.get
        production = env('APP_ENV', 'development').strip().lower() == 'production'
        if production:
            missing = [name for name in REQUIRED_IN_PRODUCTION if not env(name)]
            if missing:
                raise ConfigError(f"Missing settings: {', '.join(missing)}. See .env.example.")
        return {
            'PRODUCTION': production,
            # Outside production a throwaway key is fine: it only resets open forms on restart
            'SECRET_KEY': env('SECRET_KEY') or secrets.token_hex(32),
            'LOG_FILE': env('LOG_FILE') or str(PROJECT_ROOT / 'logs' / 'app.log'),
            'LOG_LEVEL': env('LOG_LEVEL') or 'INFO',
            'CONTENT_DIR': env('CONTENT_DIR') or str(PROJECT_ROOT / 'content'),
            'MAIL_SERVER': env('MAIL_SERVER') or None,
            'MAIL_PORT': int(env('MAIL_PORT') or 587),
            'MAIL_USE_TLS': _is_true('MAIL_USE_TLS', 'true'),
            'MAIL_USERNAME': env('MAIL_USERNAME'),
            'MAIL_PASSWORD': env('MAIL_PASSWORD'),
            'MAIL_DEFAULT_SENDER': env('MAIL_DEFAULT_SENDER'),
            'CONTACT_RECIPIENT': env('CONTACT_RECIPIENT') or 'admin@mgbrandworks.in',
            'TURNSTILE_SITE_KEY': env('TURNSTILE_SITE_KEY'),
            'TURNSTILE_SECRET_KEY': env('TURNSTILE_SECRET_KEY'),
            'BEHIND_CLOUDFLARE': _is_true('BEHIND_CLOUDFLARE'),
            'SESSION_COOKIE_SECURE': production,
            'SESSION_COOKIE_SAMESITE': 'Lax',
            'MAX_CONTENT_LENGTH': 64 * 1024,
            'WTF_CSRF_TIME_LIMIT': None,
            'RATELIMIT_STORAGE_URI': 'memory://',
        }


settings = ApplicationConfig()
