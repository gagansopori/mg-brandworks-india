import requests
from flask import current_app, request

from app.configs.logging_config import log
from app.utils.extensions import visitor_ip

VERIFY_URL = 'https://challenges.cloudflare.com/turnstile/v0/siteverify'


def passed_bot_check():
    """True if Cloudflare confirms the visitor. Skipped only when no key is set (never in production)."""
    secret = current_app.config['TURNSTILE_SECRET_KEY']
    if not secret:
        return True
    token = request.form.get('cf-turnstile-response')
    if not token:
        log.warning("Turnstile: enquiry blocked, no token.")
        return False
    try:
        reply = requests.post(VERIFY_URL, timeout=10, data={
            'secret': secret, 'response': token, 'remoteip': visitor_ip(),
        })
        passed = reply.json().get('success') is True
    except (requests.RequestException, ValueError) as e:
        log.error(f"Turnstile: could not reach Cloudflare ({type(e).__name__}).")
        return False
    if not passed:
        log.warning("Turnstile: enquiry blocked, check not passed.")
    return passed
