from conftest import make_token

CHECK_IN = "/api/v1/sessions/check-in"


def test_missing_token(client):
    response = client.post(CHECK_IN, json={"plate": "DHA-1234"})
    assert response.status_code == 401


def test_wrong_secret(client):
    token = make_token(secret="another-secret-that-is-long-enough-123")
    response = client.post(CHECK_IN, json={"plate": "DHA-1234"}, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_wrong_issuer(client):
    token = make_token(issuer="someone-else")
    response = client.post(CHECK_IN, json={"plate": "DHA-1234"}, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_expired_token(client):
    token = make_token(expires_in=-60)
    response = client.post(CHECK_IN, json={"plate": "DHA-1234"}, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_unknown_role(client):
    token = make_token(role="driver")
    response = client.get("/api/v1/sessions", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_owner_can_list(client):
    token = make_token(role="owner", username="owner")
    response = client.get("/api/v1/sessions", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
