# MG Brandworks India

Flask site. Text and photos live in `content/`, design lives in `app/`.

## Run it

    python -m venv venv
    venv/bin/pip install -r requirements.txt
    venv/bin/python main.py

Open http://127.0.0.1:5000. No setup is needed for a demo: the contact form works but says that nothing was sent. To send email, copy `.env.example` to `.env` and fill it in. Production also needs a real server such as gunicorn, run with a single worker so the form's rate limit counts correctly.

## Change content

- Site-wide text and social links: `content/site.yaml`
- People: `content/team/01-name/` (member.yaml and portrait.jpg)
- Services: `content/services/01-name/` (service.yaml and symbol.svg)
- Add one by copying a folder. The number sets the order.

A missing field or a text that is too long stops the site with a message naming the file.
`stand_in` lists fields that still need real wording. `python check_content.py` fails until none are left.
It does not check photo size yet.

## What changed from the previous version

- Settings come from environment variables or a local `.env`, instead of `secrets.json`. See `.env.example`.
- `gcs_config.py`, `style.css` (no page used it) and `resources/markdown/` are gone. Page text is in `content/`.
- `contact-bg.jpg` is resized from 7360px to 1920px wide so it loads quickly on phones.

## Logs

Everything goes to `logs/app.log` and the console. Set `LOG_FILE` to write elsewhere. A new file starts at 1 MB and five old ones are kept. To log from any file:

    from app.configs.logging_config import log
    log.info("What happened")

Never log what a visitor typed, or their email or IP address.

## Tests

    venv/bin/pip install -r requirements-dev.txt
    venv/bin/python -m pytest

Icons: Lucide (ISC) and Font Awesome Free (CC BY 4.0). Fonts: Anton and Montserrat (OFL).
