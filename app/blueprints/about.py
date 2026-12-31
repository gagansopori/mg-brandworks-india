from flask import Blueprint, current_app, render_template

about_bp = Blueprint('about', __name__)


@about_bp.route('/about')
def index():
    content = current_app.extensions['content']['pages']['about']
    return render_template('about.html', content=content)
