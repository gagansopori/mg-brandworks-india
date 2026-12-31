from flask import Blueprint, abort, render_template, send_from_directory

from app.utils.content import CONTENT_DIR, site_content

home_bp = Blueprint('home', __name__)

@home_bp.route('/')
def index():
    return render_template('home.html', site=site_content)

@home_bp.route('/home')
def index_redirect():
    return render_template('home.html', site=site_content)

@home_bp.route('/content/<path:filename>')
def content_image(filename):
    if filename not in site_content.images:
        abort(404)
    return send_from_directory(CONTENT_DIR, filename)
