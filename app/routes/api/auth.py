from flask import Blueprint, current_app, redirect, request, session, jsonify
from datetime import datetime, timedelta
from app.models import db, User
from werkzeug.security import generate_password_hash, check_password_hash
import requests

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/') # Тут зависимость от redirect_uri указанного на hh в карточке приложения 
def index():

    code = request.args.get('code')
    if code:
        try:
            token_json = current_app.hh_service.exchange_code_for_token(code)
        except Exception as e:
            current_app.logger.exception('Token exchange failed')
            return 'Token exchange failed', 500

        access_token = token_json.get('access_token')
        refresh_token = token_json.get('refresh_token')
        expires_in = token_json.get('expires_in', 3600)

        me = requests.get(
            'https://api.hh.ru/me',
            headers={
                'Authorization': f'Bearer {access_token}',
                'Accept': 'application/json',
                'User-Agent': '' #TODO: указывается с карточки приложения на hh.
            }
        ).json()

        hh_user_id = str(me.get('id'))
        first_name = me.get('first_name')
        last_name = me.get('last_name')

        user = User.query.filter_by(hh_user_id=hh_user_id).first()
        if not user:
            user = User(
                hh_user_id=hh_user_id,
                email=me.get('email') or f"{hh_user_id}@hh.local",
                password=generate_password_hash(''),
                access_token=access_token,
                refresh_token=refresh_token,
            )

        user.access_token = access_token
        user.refresh_token = refresh_token
        user.expires_at = datetime.now() + timedelta(seconds=expires_in)
        user.first_name = first_name
        user.last_name = last_name
        if me.get('email'):
            user.email = me.get('email')

        db.session.add(user)
        db.session.commit()

        session['user_id'] = user.id
    
    return redirect('/home')

@auth_bp.route('/register', methods=['POST'])
def register_user():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    first_name = (data.get("first_name") or "").strip()
    last_name = (data.get("last_name") or "").strip()

    if not all([email, password, first_name, last_name]):
        return jsonify(success=False, message="Заполните все поля"), 400

    if User.query.filter_by(email=email).first():
        return jsonify(success=False, message="Пользователь уже существует"), 409

    user = User(
        hh_user_id=f"local:{email}",
        email=email,
        password=generate_password_hash(password),
        first_name=first_name,
        last_name=last_name,
        access_token="",
        refresh_token="",
    )
    db.session.add(user)
    db.session.commit()

    session['user_id'] = user.id
    return jsonify(success=True, message="Регистрация выполнена")


@auth_bp.route('/login/existing', methods=['POST'])
def login_existing():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify(success=False, message="Укажите email и пароль"), 400

    user = User.query.filter_by(email=email).first()
    if user and check_password_hash(user.password, password):
        session['user_id'] = user.id
        return jsonify(success=True, message="Вход выполнен")

    return jsonify(success=False, message="Неверный email или пароль"), 401


@auth_bp.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect('/home')


@auth_bp.route('/api/me')
def api_me():
    uid = session.get('user_id')
    if not uid:
        return jsonify({'authenticated': False}), 200
    user = User.query.get(uid)
    if not user:
        return jsonify({'authenticated': False}), 200

    return jsonify({
        'authenticated': True,
        'id': user.id,
        'hh_user_id': user.hh_user_id,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'expires_at': user.expires_at.isoformat() if user.expires_at else None,
    })