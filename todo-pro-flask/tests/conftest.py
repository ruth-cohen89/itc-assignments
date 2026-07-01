import pytest
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from todo.service import TodoService
import app as flask_app


@pytest.fixture
def svc():
    """Fresh TodoService instance for each test."""
    return TodoService()


@pytest.fixture
def client(monkeypatch):
    """Flask test client with a fresh service injected per test."""
    fresh = TodoService()
    monkeypatch.setattr(flask_app, '_service', fresh)
    flask_app.app.config['TESTING'] = True
    with flask_app.app.test_client() as c:
        yield c
