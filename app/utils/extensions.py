from flask import current_app, request
from flask_limiter import Limiter
from flask_mail import Mail
from flask_wtf import CSRFProtect


def visitor_ip():
    # Through the tunnel every request comes from localhost, so use Cloudflare's header.
    # Only trusted when configured, because anyone can fake it on an open server.
    if current_app.config['BEHIND_CLOUDFLARE']:
        return request.headers.get('CF-Connecting-IP') or request.remote_addr
    return request.remote_addr


mail = Mail()
csrf = CSRFProtect()
limiter = Limiter(key_func=visitor_ip)
