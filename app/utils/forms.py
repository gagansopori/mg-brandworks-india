from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length

OTHER_SUBJECTS = ('Collaboration', 'Other')


class ContactForm(FlaskForm):
    name = StringField('Name', validators=[
        DataRequired(message="Please enter your name."),
        Length(min=2, max=50, message="Please use 2 to 50 characters.")
    ])
    email = StringField('Email', validators=[
        DataRequired(message="Please enter your email."),
        Email(message="Invalid email address.")
    ])
    # Choices are filled per request from the services list
    subject = SelectField('Subject')
    message = TextAreaField('Message', validators=[
        DataRequired(message="Please enter your message."),
        Length(min=10, max=1000, message="Please use 10 to 1000 characters.")
    ])
