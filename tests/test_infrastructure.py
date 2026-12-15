import socket
from unittest.mock import patch

import pytest
from sqlalchemy.exc import OperationalError

from app import create_app
from app.models import db
from config import Config


VERSION = "test-version"
HOST = "test-replica"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(Config, "APP_VERSION", VERSION)
    monkeypatch.setattr(Config, "TESTING", True, raising=False)
    monkeypatch.setattr(socket, "gethostname", lambda: HOST)
    return create_app().test_client()


@pytest.mark.parametrize(
    ("db_error", "status_code", "status"),
    [(None, 200, "ok"), (OperationalError("SELECT 1", {}, OSError()), 503, "unavailable")],
)
def test_health(client, db_error, status_code, status):
    with patch.object(db.session, "execute", side_effect=db_error) as execute:
        with patch.object(db.session, "rollback") as rollback:
            response = client.get("/health")

    assert response.status_code == status_code
    assert response.get_json() == {"status": status}
    execute.assert_called_once()
    assert str(execute.call_args.args[0]) == "SELECT 1"
    if db_error:
        rollback.assert_called_once_with()
    else:
        rollback.assert_not_called()
    assert response.headers["X-App-Version"] == VERSION
    assert response.headers["X-Served-By"] == HOST


def test_version(client):
    with patch.object(db.session, "execute") as execute:
        response = client.get("/version")

    assert response.status_code == 200
    assert response.get_json() == {"version": VERSION, "host": HOST}
    assert response.headers["X-App-Version"] == response.json["version"]
    assert response.headers["X-Served-By"] == response.json["host"]
    execute.assert_not_called()
