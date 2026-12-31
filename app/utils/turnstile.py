import logging

import requests
from flask import current_app, request

from app.utils.extensions import visitor_ip

log = logging.getLogger(__name__)
VERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'


def passed_bot_check():
    """True if Cloudflare confirms the visitor. Skipped only when no key is set (never in production)."""
    secret = current_app.config['TURNSTILE_SECRET_KEY']
    if not secret:
        return True
    token = request.form.get('cf-turnstile-response')
    if not token:
        return False
    try:
        reply = requests.post(VERIFY_URL, timeout=10, data={
            'secret': secret, 'response': token, 'remoteip': visitor_ip(),
        })
        return reply.json().get('success') is True
    except (requests.RequestException, ValueError) as e:
        log.error(f"Turnstile: check failed. Error: {e}")
        return False
