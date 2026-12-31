from pathlib import Path

from app import create_app

app = create_app()

if __name__ == '__main__':
    # Development server only. Editing a content file restarts it.
    content_files = [str(p) for p in Path('content').rglob('*') if p.is_file()]
    app.run(debug=not app.config['PRODUCTION'], extra_files=content_files)
