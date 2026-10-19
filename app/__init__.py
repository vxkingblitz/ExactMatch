from flask import Flask
from flask_migrate import Migrate
from werkzeug.middleware.proxy_fix import ProxyFix
from config import Config
from app.models import db


def create_app():
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static"
    )
    
    app.config.from_object(Config)
    # nginx overwrites these headers; app has no published host port.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    
    db.init_app(app)
    Migrate(app, db)

    with app.app_context():
        from app.services.hh_service import HHService
        from app.services.gemini_service import GeminiService

        app.hh_service = HHService()
        app.gemini_service = GeminiService()

    from app.routes.web import web_bp
    from app.routes.api.responses import responses_bp
    from app.routes.api.manual_search import manual_search_bp
    from app.routes.api.smart_search import smart_search_bp
    from app.routes.api.save_results import save_bp
    from app.routes.api.db_results import db_bp
    from app.routes.api.auth import auth_bp
    from app.routes.api.candidates import candidates_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(responses_bp)
    app.register_blueprint(manual_search_bp)
    app.register_blueprint(save_bp)
    app.register_blueprint(db_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(smart_search_bp)
    app.register_blueprint(candidates_bp)

    from app.infrastructure import configure_infrastructure
    configure_infrastructure(app)

    return app
