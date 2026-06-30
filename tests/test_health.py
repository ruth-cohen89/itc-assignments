def test_healthz_returns_200(client):
    response = client.get("/healthz")
    assert response.status_code == 200


def test_healthz_body_contains_ok(client):
    response = client.get("/healthz")
    assert b"ok" in response.data
