from flask import Blueprint, current_app, render_template

projects_bp = Blueprint('projects', __name__)


@projects_bp.route('/projects')
def index():
    content = current_app.extensions['content']['pages']['projects']
    return render_template('projects.html', content=content)
