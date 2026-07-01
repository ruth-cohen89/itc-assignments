import os
import time
import importlib
import app.state as state
import app.config as config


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


# --- readyz_not_ready_total tests ---

def test_readyz_not_ready_total_increments_on_503(client):
    state.start_time = time.time()
    client.get("/readyz")
    response = client.get("/metrics")
    body = response.data.decode()
    assert "readyz_not_ready_total 1" in body


def test_readyz_not_ready_total_not_incremented_on_200(client):
    state.start_time = time.time() - 10
    client.get("/readyz")
    response = client.get("/metrics")
    body = response.data.decode()
    assert "readyz_not_ready_total 0" in body


# --- WARMUP_SECONDS env var tests ---

def test_default_warmup_is_4(monkeypatch):
    monkeypatch.delenv("WARMUP_SECONDS", raising=False)
    importlib.reload(config)
    assert config.WARMUP_SECONDS == 4


def test_valid_warmup_env_is_used(monkeypatch):
    monkeypatch.setenv("WARMUP_SECONDS", "2")
    importlib.reload(config)
    assert config.WARMUP_SECONDS == 2


def test_invalid_warmup_env_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("WARMUP_SECONDS", "abc")
    importlib.reload(config)
    assert config.WARMUP_SECONDS == 4


def test_negative_warmup_env_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("WARMUP_SECONDS", "-1")
    importlib.reload(config)
    assert config.WARMUP_SECONDS == 4


def test_empty_warmup_env_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("WARMUP_SECONDS", "")
    importlib.reload(config)
    assert config.WARMUP_SECONDS == 4
