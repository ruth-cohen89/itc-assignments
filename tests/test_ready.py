import time
import app.state as state


def test_readyz_before_warmup_returns_503(client):
    state.start_time = time.time()
    response = client.get("/readyz")
    assert response.status_code == 503


def test_readyz_before_warmup_body(client):
    state.start_time = time.time()
    response = client.get("/readyz")
    assert b"not ready" in response.data


def test_readyz_after_warmup_returns_200(client):
    state.start_time = time.time() - 10
    response = client.get("/readyz")
    assert response.status_code == 200


def test_readyz_after_warmup_body(client):
    state.start_time = time.time() - 10
    response = client.get("/readyz")
    assert b"ready" in response.data
