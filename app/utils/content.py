"""Loads the content folder and enforces the contracts in UX-Spec.md.

A missing required field, a text over its limit or an unknown field name stops the
site from starting, with a message that names the file and the field.
"""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import markdown
import nh3
import yaml

TINTS = ('azure', 'gold', 'peach', 'mint', 'lilac', 'rose')

# field: (max length, required). None means no limit.
SITE = {'name': (30, True), 'tagline': (60, True)}
SOCIAL = {'instagram': (None, False), 'youtube': (None, False), 'linkedin': (None, False)}
CTA = {'heading': (40, True), 'text': (160, True)}
CONTACT = {'heading': (40, True), 'intro': (300, True)}
MEMBER = {'name': (40, True), 'roles': (40, True), 'bio': (220, True),
          'portrait_alt': (None, False), 'linkedin': (None, False)}
SERVICE = {'title': (30, True), 'tile_label': (18, True), 'tint': (None, True),
           'summary': (140, True), 'highlights': (None, False), 'featured': (None, False)}

PORTRAIT_TYPES = ('.jpg', '.jpeg', '.png', '.webp', '.svg')
SVG_TAGS = {'svg', 'g', 'path', 'circle', 'ellipse', 'rect', 'line', 'polyline', 'polygon'}
SVG_IGNORED = {'metadata', 'title', 'desc'}  # Design tools add these; they draw nothing
SVG_ATTRS = {'viewBox', 'd', 'cx', 'cy', 'r', 'rx', 'ry', 'x', 'y', 'width', 'height',
             'x1', 'y1', 'x2', 'y2', 'points', 'transform'}
PLACEHOLDER = re.compile(r'lorem ipsum|\bTODO\b|\bTBD\b|your (text|name) here', re.I)


class ContentError(ValueError):
    pass


def _read_yaml(path):
    if not path.is_file():
        raise ContentError(f"{path} is missing.")
    try:
        data = yaml.safe_load(path.read_text(encoding='utf-8'))
    except yaml.YAMLError as e:
        raise ContentError(f"{path} could not be read. {e}") from e
    if not isinstance(data, dict):
        raise ContentError(f"{path} should be a list of 'field: value' lines.")
    return data


def _check(data, fields, where):
    """Returns only the known fields, trimmed, or raises ContentError."""
    data = data or {}
    unknown = set(data) - set(fields)
    if unknown:
        raise ContentError(f"{where}: unknown field '{sorted(unknown)[0]}'.")
    result = {}
    for field, (limit, required) in fields.items():
        value = data.get(field)
        if isinstance(value, str):
            value = ' '.join(value.split())
        if value in (None, ''):
            if required:
                raise ContentError(f"{where}: '{field}' is missing.")
            result[field] = None
            continue
        if limit:
            value = str(value)
            if len(value) > limit:
                raise ContentError(f"{where}: '{field}' is {len(value)} characters, the limit is {limit}.")
        result[field] = value
    return result


def _check_url(value, where):
    if value and not str(value).startswith('https://'):
        raise ContentError(f"{where} must be a full link starting with https://")


def load_icon(path, css_class):
    """Reads an SVG icon and rebuilds it from a short list of safe shapes."""
    if not path.is_file():
        raise ContentError(f"{path} is missing.")
    source = path.read_text(encoding='utf-8')
    if '<!DOCTYPE' in source or '<!ENTITY' in source:
        raise ContentError(f"{path} is not a plain SVG icon.")
    try:
        root = ET.fromstring(source)
    except ET.ParseError as e:
        raise ContentError(f"{path} is not a valid SVG icon.") from e

    def rebuild(node):
        tag = node.tag.split('}')[-1]
        if tag not in SVG_TAGS:
            raise ContentError(f"{path} contains '{tag}', which is not allowed in an icon.")
        clean = ET.Element(tag, {k: v for k, v in node.attrib.items() if k in SVG_ATTRS})
        clean.extend(rebuild(child) for child in node
                     if child.tag.split('}')[-1] not in SVG_IGNORED)
        return clean

    svg = rebuild(root)
    for size in ('width', 'height'):
        svg.attrib.pop(size, None)
    svg.set('class', css_class)
    svg.set('aria-hidden', 'true')
    return ET.tostring(svg, encoding='unicode')


def _numbered_folders(parent, label):
    folders = sorted(p for p in parent.glob('*') if p.is_dir())
    for folder in folders:
        if not re.fullmatch(r'\d{2}-[a-z0-9-]+', folder.name):
            raise ContentError(f"{folder}: name it like 01-short-name.")
    if not 1 <= len(folders) <= 6:
        raise ContentError(f"{parent}: needs 1 to 6 {label}, found {len(folders)}.")
    return folders


def _load_member(folder):
    path = folder / 'member.yaml'
    data = _read_yaml(path)
    stand_in = data.pop('stand_in', None) or []
    member = _check(data, MEMBER, path)
    _check_url(member['linkedin'], f"{path}: 'linkedin'")
    portraits = [folder / f'portrait{ext}' for ext in PORTRAIT_TYPES if (folder / f'portrait{ext}').is_file()]
    if not portraits:
        raise ContentError(f"{folder}: portrait photo is missing (portrait.jpg).")
    member['portrait'] = f'{folder.name}/{portraits[0].name}'
    member['portrait_alt'] = member['portrait_alt'] or f"Portrait of {member['name']}"
    return member, [f'{path}: {field}' for field in stand_in]


def _load_service(folder):
    path = folder / 'service.yaml'
    data = _read_yaml(path)
    stand_in = data.pop('stand_in', None) or []
    service = _check(data, SERVICE, path)
    if service['tint'] not in TINTS:
        raise ContentError(f"{path}: 'tint' must be one of {', '.join(TINTS)}.")
    highlights = service['highlights'] or []
    if not isinstance(highlights, list) or len(highlights) > 3 or any(len(str(h)) > 40 for h in highlights):
        raise ContentError(f"{path}: 'highlights' takes up to 3 lines of 40 characters each.")
    service['highlights'] = highlights
    service['slug'] = folder.name[3:]
    service['symbol'] = load_icon(folder / 'symbol.svg', 'line-icon')
    return service, [f'{path}: {field}' for field in stand_in]


def _load_page(path):
    if not path.is_file():
        raise ContentError(f"{path} is missing.")
    # nh3 strips scripts and anything else unsafe from the rendered markdown
    return nh3.clean(markdown.markdown(path.read_text(encoding='utf-8')))


def load_content(content_dir):
    root = Path(content_dir)
    content = {'stand_ins': []}

    site_path = root / 'site.yaml'
    site = _read_yaml(site_path)
    content['stand_ins'] += [f'{site_path}: {field}' for field in site.get('stand_in') or []]
    for section, fields in (('brand', SITE), ('social', SOCIAL), ('cta', CTA), ('contact', CONTACT)):
        content[section] = _check(site.get(section), fields, f'{site_path}, {section}')
    for name, url in content['social'].items():
        _check_url(url, f"{site_path}, social: '{name}'")
    instagram = content['social']['instagram']
    # ig.me opens a direct message, in the app on phones
    content['instagram_dm'] = instagram and 'https://ig.me/m/' + instagram.rstrip('/').split('/')[-1]

    for key, loader, label in (('team', _load_member, 'people'), ('services', _load_service, 'services')):
        content[key] = []
        for folder in _numbered_folders(root / key, label):
            item, stand_ins = loader(folder)
            content[key].append(item)
            content['stand_ins'] += stand_ins

    content['pages'] = {name: _load_page(root / 'pages' / f'{name}.md') for name in ('about', 'projects')}
    return content


def publish_problems(content_dir):
    """Everything that is fine in a demo but must not go live."""
    problems = [f'{item} is still stand-in content.' for item in load_content(content_dir)['stand_ins']]
    root = Path(content_dir)
    for path in sorted(root.rglob('*')):
        if path.suffix in ('.yaml', '.md') and PLACEHOLDER.search(path.read_text(encoding='utf-8')):
            problems.append(f'{path} still has placeholder text.')
    return problems
