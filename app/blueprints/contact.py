from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from app.services.email_service import EmailService
from app.utils.extensions import limiter
from app.utils.forms import OTHER_SUBJECTS, ContactForm
from app.utils.turnstile import passed_bot_check

contact_bp = Blueprint('contact', __name__)


@contact_bp.route('/contact', methods=['GET', 'POST'])
@limiter.limit('5 per hour', methods=['POST'])
def index():
    services = current_app.extensions['content']['services']
    form = ContactForm()
    form.subject.choices = [s['title'] for s in services] + list(OTHER_SUBJECTS)

    if request.method == 'GET':
        # The tiles on Home link here with ?service=slug
        picked = request.args.get('service')
        form.subject.data = next((s['title'] for s in services if s['slug'] == picked), None)
    elif not form.validate_on_submit():
        flash("Please correct the errors in the form.", "danger")
    elif not passed_bot_check():
        flash("We couldn't confirm you're human. Please try again.", "danger")
    elif not current_app.config['MAIL_SERVER']:
        flash("Demo mode: the form works, but email isn't set up yet, so nothing was sent.", "danger")
    elif EmailService(form.data).send_email():
        flash("Message sent!", "success")
        return redirect(url_for('contact.index', _anchor='contact-form'))
    else:
        flash("Failed to send message. Please try again...", "danger")
    return render_template('contact.html', form=form)
