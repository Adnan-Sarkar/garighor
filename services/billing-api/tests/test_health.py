def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "billing-api"}


def test_ready_when_database_is_up(client):
    assert client.get("/ready").status_code == 200


def test_not_ready_when_database_is_down(client, store):
    store.down = True
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "database unavailable"


def test_not_ready_while_shutting_down(client):
    client.app.state.shutting_down = True
    assert client.get("/ready").status_code == 503


def test_metrics_exposed(client):
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "parking_invoices_total" in response.text
