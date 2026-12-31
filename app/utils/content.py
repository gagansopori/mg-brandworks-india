import re
from pathlib import Path

import yaml

CONTENT_DIR = Path(__file__).resolve().parents[2] / 'content'
TINTS = ('azure', 'gold', 'peach', 'mint', 'lilac', 'rose')

# Required fields and their longest length, as agreed in UX-Spec.md
BRAND = {'name': 30, 'tagline': 60}
CTA = {'heading': 40, 'text': 160}
MEMBER = {'name': 40, 'roles': 40, 'bio': 220}
SERVICE = {'title': 30, 'tile_label': 18, 'tint': 10, 'summary': 140}


class ContentError(ValueError):
    """A content file breaks the rules. The message names the file and the field."""


class SiteContent:
    """Holds the text and photos from the content folder. Loaded once, in create_app()."""

    def init_app(self, app):
        path = CONTENT_DIR / 'site.yaml'
        site = self._read(path)
        self.brand = self._check(site.get('brand'), BRAND, path)
        self.cta = self._check(site.get('cta'), CTA, path)
        # ig.me opens a direct message, in the app on phones
        instagram = site.get('instagram')
        self.instagram_dm = instagram and 'https://ig.me/m/' + instagram.rstrip('/').split('/')[-1]

        self.team = [self._load_member(folder) for folder in self._folders('team')]
        self.services = [self._load_service(folder) for folder in self._folders('services')]
        # The only files from the content folder that visitors can open
        self.images = {m['portrait'] for m in self.team} | {s['symbol'] for s in self.services}

    def _load_member(self, folder):
        path = folder / 'member.yaml'
        data = self._read(path)
        member = self._check(data, MEMBER, path)
        member['portrait'] = self._image(folder, 'portrait.jpg', 'portrait.png')
        member['portrait_alt'] = data.get('portrait_alt') or f"Portrait of {member['name']}"
        member['linkedin'] = data.get('linkedin')
        return member

    def _load_service(self, folder):
        path = folder / 'service.yaml'
        data = self._read(path)
        service = self._check(data, SERVICE, path)
        if service['tint'] not in TINTS:
            raise ContentError(f"{path}: 'tint' must be one of {', '.join(TINTS)}.")
        service['highlights'] = data.get('highlights') or []
        if len(service['highlights']) > 3 or any(len(str(h)) > 40 for h in service['highlights']):
            raise ContentError(f"{path}: 'highlights' takes up to 3 lines of 40 characters.")
        service['slug'] = folder.name[3:]
        service['symbol'] = self._image(folder, 'symbol.svg')
        return service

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

    @staticmethod
    def _folders(kind):
        """Folders named like 01-short-name. The number sets the order."""
        folders = sorted(p for p in (CONTENT_DIR / kind).glob('*') if re.fullmatch(r'\d\d-[a-z0-9-]+', p.name))
        if not 1 <= len(folders) <= 6:
            raise ContentError(f"content/{kind} needs 1 to 6 folders named like 01-name, found {len(folders)}.")
        return folders

    @staticmethod
    def _image(folder, *names):
        for name in names:
            if (folder / name).is_file():
                return (folder / name).relative_to(CONTENT_DIR).as_posix()
        raise ContentError(f"{folder}: {names[0]} is missing.")


site_content = SiteContent()
