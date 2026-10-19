"""Explicit database lifecycle and bounded HTTP telemetry."""
import logging
import time

from flask import Response, g, jsonify, request
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.models import db


def configure_infrastructure(app):
    registry = CollectorRegistry()
    labels = ('method', 'route', 'status')
    requests = Counter('http_requests_total', 'HTTP requests excluding metrics', labels, registry=registry)
    duration = Histogram('http_request_duration_seconds', 'HTTP request duration', labels, registry=registry)
    app.logger.setLevel(logging.INFO)

    @app.before_request
    def start_timer():
        g.request_started = time.perf_counter()

    @app.after_request
    def record_request(response):
        if request.path == '/metrics':
            return response
        route = request.url_rule.rule if request.url_rule else 'unmatched'
        method = request.method if request.method in {'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS'} else 'OTHER'
        elapsed = time.perf_counter() - g.request_started
        values = (method, route, str(response.status_code))
        requests.labels(*values).inc()
        duration.labels(*values).observe(elapsed)
        app.logger.info('http method=%s route=%s status=%s duration=%.6f', *values, elapsed)
        return response

    @app.get('/metrics')
    def metrics():
        return Response(generate_latest(registry), content_type=CONTENT_TYPE_LATEST)

    @app.get('/health')
    def health():
        try:
            db.session.execute(text('SELECT 1'))
        except SQLAlchemyError:
            db.session.rollback()
            return jsonify(status='unavailable'), 503
        return jsonify(status='ok')

    @app.cli.command('init-db')
    def init_db():
        db.create_all()
        if db.engine.dialect.name == 'postgresql':
            column = next(c for c in inspect(db.engine).get_columns('users') if c['name'] == 'password')
            if column['type'].length is not None and column['type'].length < 255:
                db.session.execute(text('ALTER TABLE users ALTER COLUMN password TYPE VARCHAR(255)'))
                db.session.commit()

    @app.cli.command('seed-demo')
    def seed_demo():
        from app.seed_test_data import seed_test_data_if_empty
        seed_test_data_if_empty()

    @app.cli.command('seed-demo-if-empty')
    def seed_demo_if_empty():
        """Populate a new database without changing imported records."""
        from app.models import TestVacancy
        if db.session.execute(db.select(TestVacancy.id).limit(1)).first() is None:
            from app.seed_test_data import seed_test_data_if_empty
            seed_test_data_if_empty()
