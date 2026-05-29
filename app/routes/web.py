from flask import Blueprint, render_template

web_bp = Blueprint('web', __name__)

@web_bp.route('/home')
def index(): return render_template('index.html')

@web_bp.route('/responses')
def responses(): return render_template('responses.html')

@web_bp.route('/manual_search')
def llm(): return render_template('manual_search.html')

@web_bp.route('/database')
def bd(): return render_template('db.html')

@web_bp.route('/smart_search')
def smart_search(): return render_template('smart_search.html')

@web_bp.route('/statistics')
def statistics(): return render_template('statistics.html')

@web_bp.route('/login')
def login(): return render_template('login.html')

@web_bp.route('/register')
def register(): return render_template('register.html')