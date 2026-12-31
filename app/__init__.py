from flask import Flask

from app.blueprints.about import about_bp
from app.blueprints.contact import contact_bp
from app.blueprints.errors import errors_bp
from app.blueprints.home import home_bp
from app.blueprints.media import media_bp
from app.blueprints.projects import projects_bp
from app.configs.app_config import settings
from app.configs.logging_config import LoggerConfig
from app.utils.content import load_content
from app.utils.extensions import csrf, limiter, mail
from app.utils.template_helpers import register_helpers


def create_app(overrides=None):

    LoggerConfig.setup(log_level='INFO')
    log = LoggerConfig.get_logger(__name__)

    app = Flask(__name__)
    app.config.from_mapping(settings.flask_config)
    app.config.update(overrides or {})

    # Fails here, with a plain message, if a content file breaks the contract
    app.extensions['content'] = load_content(app.config['CONTENT_DIR'])

    mail.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    register_helpers(app)

    app.register_blueprint(home_bp)
    app.register_blueprint(about_bp)
    app.register_blueprint(projects_bp)
    app.register_blueprint(contact_bp)
    app.register_blueprint(media_bp)
    app.register_blueprint(errors_bp)

    @app.after_request
    def security_headers(response):
        turnstile = 'https://challenges.cloudflare.com'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; img-src 'self' data:; object-src 'none'; "
            f"script-src 'self' {turnstile}; frame-src {turnstile}; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        )
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        return response

    log.info("Application Factory: site ready.")
    return app
