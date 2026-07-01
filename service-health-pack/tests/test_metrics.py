import time
import app.state as state


def test_metrics_returns_200(client):
    response = client.get("/metrics")
    assert response.status_code == 200


def test_metrics_shows_all_counter_keys(client):
    response = client.get("/metrics")
    body = response.data.decode()
    assert "healthz_requests_total" in body
    assert "readyz_requests_total" in body
    assert "metrics_requests_total" in body
    assert "readyz_not_ready_total" in body


def test_healthz_counter_increments(client):
    client.get("/healthz")
    client.get("/healthz")
    response = client.get("/metrics")
    body = response.data.decode()
    assert "healthz_requests_total 2" in body


def test_readyz_counter_increments(client):
    state.start_time = time.time() - 10
    client.get("/readyz")
    client.get("/readyz")
    response = client.get("/metrics")
    body = response.data.decode()
    assert "readyz_requests_total 2" in body


def test_metrics_self_counts(client):
    client.get("/metrics")
    response = client.get("/metrics")
    body = response.data.decode()
    assert "metrics_requests_total 2" in body


def test_metrics_shows_latency_buckets(client):
    response = client.get("/metrics")
    body = response.data.decode()
    assert "latency_bucket_le_10ms" in body
    assert "latency_bucket_le_50ms" in body
    assert "latency_bucket_le_100ms" in body
    assert "latency_bucket_gt_100ms" in body


def test_latency_bucket_increments_after_requests(client):
    client.get("/healthz")
    response = client.get("/metrics")
    body = response.data.decode()
    total = sum(
        int(line.split()[1])
        for line in body.splitlines()
        if line.startswith("latency_bucket_")
    )
    assert total >= 1
