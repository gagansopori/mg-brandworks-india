from flask import Blueprint, render_template

from app.configs.logging_config import log

errors_bp = Blueprint('errors', __name__)


@errors_bp.app_errorhandler(400)
def bad_request(e):
    return render_template('error.html', heading="That didn't go through",
                           message="The page may have been open for a while. Please go back, refresh and try again."), 400


@errors_bp.app_errorhandler(404)
def page_not_found(e):
    return render_template('error.html', heading="Page not found",
                           message="This page doesn't exist, or it has moved."), 404


@errors_bp.app_errorhandler(429)
def too_many_requests(e):
    log.warning("Rate limit: enquiry blocked, too many messages from one visitor.")
    return render_template('error.html', heading="Too many messages",
                           message="You've sent a few messages already. Please try again in an hour."), 429


@errors_bp.app_errorhandler(500)
def internal_server_error(e):
    return render_template('error.html', heading="Something went wrong",
                           message="That's on us. Please try again in a few minutes."), 500
