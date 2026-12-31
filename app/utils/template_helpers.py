from pathlib import Path

from markupsafe import Markup

from app.utils.content import load_icon


def register_helpers(app):
    icons = {p.stem: Markup(load_icon(p, 'brand-icon'))
             for p in (Path(app.static_folder) / 'icons').glob('*.svg')}

    @app.context_processor
    def shared():
        return {
            'site': app.extensions['content'],
            'brand_icon': icons.__getitem__,
        }
