from flask import Blueprint, redirect, render_template, url_for

home_bp = Blueprint('home', __name__)


@home_bp.route('/')
def index():
    return render_template('home.html')


@home_bp.route('/home')
def index_redirect():
    return redirect(url_for('home.index'), code=301)
