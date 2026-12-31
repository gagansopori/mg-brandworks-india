import logging

from flask import current_app
from flask_mail import Message

from app.utils.extensions import mail

log = logging.getLogger(__name__)


class EmailService:
    def __init__(self, user_data):
        # Collapse line breaks so nothing can be smuggled into the email headers
        self.sender_name = ' '.join(user_data['name'].split())
        self.sender_email = user_data['email'].strip()
        self.subject = user_data['subject']
        self.body_content = user_data['message']

    def send_email(self):
        """Forwards an enquiry. Sent from the site's own address, with the visitor in Reply-To."""
        msg = Message(
            subject=f"Website enquiry: {self.subject}",
            recipients=[current_app.config['CONTACT_RECIPIENT']],
            reply_to=self.sender_email,
            body=f"From: {self.sender_name} <{self.sender_email}>\n"
                 f"Subject: {self.subject}\n\n{self.body_content}",
        )
        try:
            mail.send(msg)
            log.info("Email Service: enquiry sent.")
            return True
        except Exception as e:
            # The type only: mail server errors can repeat the visitor's address
            log.error(f"Email Service: failed to send enquiry ({type(e).__name__}).")
            return False
