import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests

from app import create_app
from app.configs.app_config import REQUIRED_IN_PRODUCTION, ConfigError, settings
from app.utils.content import ContentError, load_content, publish_problems
from app.utils.extensions import limiter, mail

CONTENT = Path(__file__).resolve().parents[1] / 'content'
ENQUIRY = {'name': 'Asha', 'email': 'asha@example.com', 'subject': 'Brand Strategy',
           'message': 'Hello, I need a new brand.'}


@pytest.fixture(autouse=True)
def log_file(tmp_path, monkeypatch):
    path = tmp_path / 'logs' / 'app.log'
    monkeypatch.setenv('LOG_FILE', str(path))
    return path


@pytest.fixture
def content(tmp_path):
    return Path(shutil.copytree(CONTENT, tmp_path / 'content'))


def make_client(**config):
    app = create_app({'TESTING': True, 'WTF_CSRF_ENABLED': False, 'MAIL_SERVER': 'mail.test',
                      'MAIL_DEFAULT_SENDER': 'site@example.com', 'TURNSTILE_SECRET_KEY': None, **config})
    with app.app_context():
        limiter.reset()
    return app.test_client()


def edit(path, old, new):
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))


def test_pages_load():
    client = make_client()
    for url in ('/', '/about', '/projects', '/contact', '/media/team/01-manasi-gaur/portrait.jpg'):
        assert client.get(url).status_code == 200, url
    assert client.get('/nope').status_code == 404
    assert client.get('/media/team/01-manasi-gaur/member.yaml').status_code == 404


def test_tile_prefills_subject():
    page = make_client().get('/contact?service=social-media').text
    assert '<option selected>Social Media Management</option>' in page


def test_enquiry_comes_from_the_site_with_visitor_in_reply_to():
    client = make_client()
    with mail.record_messages() as sent:
        assert client.post('/contact', data=ENQUIRY).status_code == 302
    assert sent[0].sender == 'site@example.com'
    assert sent[0].reply_to == 'asha@example.com'


def test_form_never_claims_success_without_email_setup():
    page = make_client(MAIL_SERVER=None).post('/contact', data=ENQUIRY).text
    assert 'nothing was sent' in page and 'Message sent!' not in page


def test_bad_input_is_rejected_and_kept():
    client = make_client()
    with mail.record_messages() as sent:
        page = client.post('/contact', data={**ENQUIRY, 'email': 'nope'}).text
        client.post('/contact', data={**ENQUIRY, 'subject': 'Free money'})
    assert 'Invalid email address.' in page and ENQUIRY['message'] in page
    assert not sent


def test_csrf_and_bot_check_are_enforced():
    assert make_client(WTF_CSRF_ENABLED=True).post('/contact', data=ENQUIRY).status_code == 400
    page = make_client(TURNSTILE_SECRET_KEY='x').post('/contact', data=ENQUIRY).text
    assert 'confirm you&#39;re human' in page


@pytest.mark.parametrize('answer, status', [({'success': True}, 302), ({'success': False}, 200), (None, 200)])
def test_cloudflare_decides_on_the_server(monkeypatch, answer, status):
    def verify(url, timeout, data):
        assert data['secret'] == 'x' and data['response'] == 'token'
        if answer is None:
            raise requests.ConnectionError
        return SimpleNamespace(json=lambda: answer)

    monkeypatch.setattr('app.utils.turnstile.requests.post', verify)
    client = make_client(TURNSTILE_SECRET_KEY='x')
    with mail.record_messages() as sent:
        reply = client.post('/contact', data={**ENQUIRY, 'cf-turnstile-response': 'token'})
    assert reply.status_code == status
    assert len(sent) == (status == 302)


def test_visitor_ip_header_only_counts_behind_cloudflare():
    for behind, last in ((True, 302), (False, 429)):
        client = make_client(BEHIND_CLOUDFLARE=behind)
        codes = [client.post('/contact', data=ENQUIRY, headers={'CF-Connecting-IP': f'10.0.0.{n}'}).status_code
                 for n in range(6)]
        assert codes[-1] == last


def test_production_names_missing_settings(monkeypatch):
    for name in REQUIRED_IN_PRODUCTION:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv('APP_ENV', 'production')
    with pytest.raises(ConfigError, match='SECRET_KEY.*TURNSTILE_SECRET_KEY'):
        settings.flask_config


def test_crash_shows_branded_page_and_is_logged(log_file):
    app = create_app({'PROPAGATE_EXCEPTIONS': False})
    app.add_url_rule('/crash', view_func=lambda: 1 / 0)
    reply = app.test_client().get('/crash')
    assert reply.status_code == 500 and 'Something went wrong' in reply.text
    assert 'ZeroDivisionError' in log_file.read_text()


def test_every_event_reaches_the_file_without_visitor_details(log_file):
    client = make_client()
    for _ in range(6):
        client.post('/contact', data=ENQUIRY)
    make_client(TURNSTILE_SECRET_KEY='x').post('/contact', data=ENQUIRY)
    text = log_file.read_text()
    assert text.count('site ready') == 2
    assert text.count('email_service.send_email') == 5
    assert text.count('Rate limit: enquiry blocked') == 1
    assert text.count('Turnstile: enquiry blocked') == 1
    for private in (ENQUIRY['name'], ENQUIRY['email'], ENQUIRY['message'], '127.0.0.1'):
        assert private not in text


def test_broken_content_is_logged_and_bad_log_path_does_not_stop_the_site(log_file, content, tmp_path, capsys):
    edit(content / 'site.yaml', 'name: MG Brandworks India', 'name:')
    with pytest.raises(ContentError):
        make_client(CONTENT_DIR=str(content))
    assert "'name' is missing" in log_file.read_text()
    (tmp_path / 'blocked').write_text('')
    assert make_client(LOG_FILE=str(tmp_path / 'blocked' / 'app.log')).get('/').status_code == 200
    assert 'console only' in capsys.readouterr().out


def test_rate_limit():
    client = make_client()
    codes = [client.post('/contact', data=ENQUIRY).status_code for _ in range(6)]
    assert codes == [302] * 5 + [429]


def test_second_member_flips_and_blank_social_hides(content):
    shutil.copytree(content / 'team/01-manasi-gaur', content / 'team/02-new-person')
    edit(content / 'site.yaml', 'https://www.instagram.com/mg.brandworks.ind/', '')
    page = make_client(CONTENT_DIR=str(content)).get('/').text
    assert page.count('home-about flipped') == 1
    assert 'Instagram' not in page and 'YouTube' in page


@pytest.mark.parametrize('file, old, new, message', [
    ('team/01-manasi-gaur/member.yaml', 'name: Manasi Gaur', 'name:', "'name' is missing"),
    ('site.yaml', 'name: MG Brandworks India', 'name: ' + 'x' * 31, 'the limit is 30'),
    ('services/01-brand-strategy/service.yaml', 'tint: gold', 'tint: neon', "'tint' must be"),
    ('services/01-brand-strategy/symbol.svg', '<circle', '<script>1</script><circle', 'not allowed'),
])
def test_broken_content_is_named(content, file, old, new, message):
    edit(content / file, old, new)
    with pytest.raises(ContentError, match=message):
        load_content(content)


def test_icon_metadata_is_ignored(content):
    edit(content / 'services/01-brand-strategy/symbol.svg', '<circle', '<metadata><x>big</x></metadata><circle')
    symbol = load_content(content)['services'][0]['symbol']
    assert 'metadata' not in symbol and 'circle' in symbol


def test_markdown_is_sanitized_and_stand_ins_block_publishing(content):
    (content / 'pages/about.md').write_text('# Hi\n<script>alert(1)</script> lorem ipsum')
    assert '<script' not in load_content(content)['pages']['about']
    problems = '\n'.join(publish_problems(content))
    assert 'about.md still has placeholder text' in problems
    assert 'bio is still stand-in' in problems
