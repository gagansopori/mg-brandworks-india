from pathlib import Path

import yaml

CONTENT_DIR = Path(__file__).resolve().parents[2] / 'content'

# Required fields and their longest length, as agreed in UX-Spec.md
BRAND = {'name': 30, 'tagline': 60}


class ContentError(ValueError):
    """A content file breaks the rules. The message names the file and the field."""


class SiteContent:
    """Holds the text and photos from the content folder. Loaded once, in create_app()."""

    def init_app(self, app):
        path = CONTENT_DIR / 'site.yaml'
        site = self._read(path)
        self.brand = self._check(site.get('brand'), BRAND, path)

    @staticmethod
    def _read(path):
        try:
            return yaml.safe_load(path.read_text(encoding='utf-8')) or {}
        except (OSError, yaml.YAMLError) as e:
            raise ContentError(f"{path} could not be read. {e}") from e

    @staticmethod
    def _check(data, limits, path):
        checked = {}
        for field, limit in limits.items():
            text = str((data or {}).get(field) or '').strip()
            if not text:
                raise ContentError(f"{path}: '{field}' is missing.")
            if len(text) > limit:
                raise ContentError(f"{path}: '{field}' is {len(text)} characters, the limit is {limit}.")
            checked[field] = text
        return checked


site_content = SiteContent()
