from pathlib import Path

from flask import Blueprint, abort, current_app, send_from_directory

media_bp = Blueprint('media', __name__)


@media_bp.route('/media/team/<path:filename>')
def portrait(filename):
    # Only portraits the site actually uses, so nothing else in the content folder is reachable
    if filename not in {m['portrait'] for m in current_app.extensions['content']['team']}:
        abort(404)
    return send_from_directory(Path(current_app.config['CONTENT_DIR']).resolve() / 'team', filename)
