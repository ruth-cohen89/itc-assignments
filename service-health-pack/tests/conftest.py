import pytest
import app.state as state
from app import create_app


@pytest.fixture
def client():
    flask_app = create_app()
    flask_app.config["TESTING"] = True
    state.counters["/healthz"] = 0
    state.counters["/readyz"] = 0
    state.counters["/metrics"] = 0
    state.counters["readyz_not_ready"] = 0
    for key in state.latency_buckets:
        state.latency_buckets[key] = 0
    with flask_app.test_client() as c:
        yield c
