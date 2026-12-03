from conftest import auth, visit

TARIFF = "/api/v1/tariff"
NEW = {"currency": "usd", "grace_minutes": 0, "first_hour_fee": 2, "extra_hour_fee": 1}


def test_staff_can_read_the_tariff(client):
    response = client.get(TARIFF, headers=auth())
    assert response.status_code == 200
    assert response.json() == {"currency": "BDT", "grace_minutes": 10, "first_hour_fee": 30, "extra_hour_fee": 20}


def test_owner_changes_the_tariff_for_new_invoices(client):
    response = client.put(TARIFF, json=NEW, headers=auth("owner"))
    assert response.status_code == 200
    assert response.json()["currency"] == "USD"
    invoice = client.post("/api/v1/invoices", json=visit(minutes=95), headers=auth()).json()
    assert invoice["amount"] == 3
    assert invoice["currency"] == "USD"


def test_caretaker_cannot_change_the_tariff(client):
    assert client.put(TARIFF, json=NEW, headers=auth()).status_code == 403


def test_tariff_is_validated(client):
    assert client.put(TARIFF, json={**NEW, "currency": "TAKA"}, headers=auth("owner")).status_code == 400
    assert client.put(TARIFF, json={**NEW, "first_hour_fee": -1}, headers=auth("owner")).status_code == 400
