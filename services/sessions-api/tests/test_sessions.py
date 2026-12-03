import httpx
from conftest import auth

CHECK_IN = "/api/v1/sessions/check-in"
CHECK_OUT = "/api/v1/sessions/check-out"
TAKE = "/api/v1/spaces/take"
RELEASE = "/api/v1/spaces/release"
INVOICES = "/api/v1/invoices"


def check_in(client, plate="DHA-1234", email=None):
    return client.post(CHECK_IN, json={"plate": plate, "email": email}, headers=auth())


def test_check_in_saves_visit_and_takes_a_space(client, upstream):
    response = check_in(client, plate="  dha   1234 ", email=" Driver@Example.com ")
    assert response.status_code == 201
    body = response.json()
    assert body["plate"] == "DHA 1234"
    assert body["email"] == "driver@example.com"
    assert body["checked_in_by"] == "gate1"
    assert body["exited_at"] is None
    assert upstream.free == 9
    assert upstream.calls[0].headers["authorization"].startswith("Bearer ")


def test_check_in_without_email(client):
    response = check_in(client, email="")
    assert response.status_code == 201
    assert response.json()["email"] is None


def test_same_plate_cannot_enter_twice(client, upstream):
    assert check_in(client).status_code == 201
    response = check_in(client, plate="dha-1234")
    assert response.status_code == 409
    assert response.json() == {"error": "This car is already inside"}
    assert upstream.count(TAKE) == 1


def test_parking_full(client, upstream):
    upstream.free = 0
    response = check_in(client)
    assert response.status_code == 409
    assert response.json() == {"error": "Parking is full"}


def test_invalid_plate(client, upstream):
    for plate in ["", "A", "DHA@123", "X" * 21]:
        assert check_in(client, plate=plate).status_code == 400
    assert upstream.calls == []


def test_invalid_email(client):
    response = check_in(client, email="not-an-email")
    assert response.status_code == 400
    assert response.json() == {"error": "Email address is not valid"}


def test_missing_plate_field(client):
    response = client.post(CHECK_IN, json={}, headers=auth())
    assert response.status_code == 400


def test_space_is_freed_when_saving_the_visit_fails(client, store, upstream):
    store.fail_insert = True
    response = check_in(client)
    assert response.status_code == 503
    assert upstream.count(TAKE) == 1
    assert upstream.count(RELEASE) == 1
    assert upstream.free == 10
    assert store.visits == {}


def test_spaces_down_returns_clear_error(client, upstream):
    upstream.queue(TAKE, httpx.ConnectError("refused"), httpx.ConnectError("refused"))
    response = check_in(client)
    assert response.status_code == 503
    assert response.json() == {"error": "Spaces service is not responding. Try again in a moment."}
    assert upstream.count(TAKE) == 2


def test_spaces_connect_error_is_retried_once(client, upstream):
    upstream.queue(TAKE, httpx.ConnectError("refused"))
    assert check_in(client).status_code == 201
    assert upstream.count(TAKE) == 2


def test_take_is_not_retried_after_a_read_timeout(client, upstream):
    upstream.queue(TAKE, httpx.ReadTimeout("slow"))
    assert check_in(client).status_code == 503
    assert upstream.count(TAKE) == 1


def test_check_out_returns_fee_and_frees_space(client, store, upstream):
    visit_id = check_in(client).json()["id"]
    response = client.post(CHECK_OUT, json={"plate": "dha-1234"}, headers=auth())
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == visit_id
    assert body["fee"] == 50
    assert body["currency"] == "BDT"
    assert body["minutes"] == 95
    assert body["invoice_id"] == "7"
    assert body["exited_at"] is not None
    assert upstream.free == 10
    assert store.find_open("DHA-1234") is None


def test_check_out_unknown_plate(client):
    response = client.post(CHECK_OUT, json={"plate": "NOPE-1"}, headers=auth())
    assert response.status_code == 404


def test_billing_down_keeps_the_visit_open(client, store, upstream):
    check_in(client)
    upstream.queue(INVOICES, httpx.ReadTimeout("slow"), 500)
    response = client.post(CHECK_OUT, json={"plate": "DHA-1234"}, headers=auth())
    assert response.status_code == 503
    assert response.json() == {"error": "Billing service is not responding. Try again in a moment."}
    assert upstream.count(INVOICES) == 2
    assert upstream.count(RELEASE) == 0
    assert store.find_open("DHA-1234") is not None


def test_billing_timeout_is_retried_once(client, upstream):
    check_in(client)
    upstream.queue(INVOICES, httpx.ReadTimeout("slow"))
    response = client.post(CHECK_OUT, json={"plate": "DHA-1234"}, headers=auth())
    assert response.status_code == 200
    assert upstream.count(INVOICES) == 2


def test_release_failure_keeps_the_visit_open(client, store, upstream):
    check_in(client)
    upstream.queue(RELEASE, 503, 503)
    response = client.post(CHECK_OUT, json={"plate": "DHA-1234"}, headers=auth())
    assert response.status_code == 503
    assert store.find_open("DHA-1234") is not None


def test_car_can_return_after_leaving(client):
    check_in(client)
    client.post(CHECK_OUT, json={"plate": "DHA-1234"}, headers=auth())
    assert check_in(client).status_code == 201


def test_list_and_get(client):
    first = check_in(client, plate="AAA-1").json()
    check_in(client, plate="BBB-2")
    client.post(CHECK_OUT, json={"plate": "AAA-1"}, headers=auth())

    open_items = client.get("/api/v1/sessions?status=open", headers=auth()).json()["items"]
    closed_items = client.get("/api/v1/sessions?status=closed", headers=auth()).json()["items"]
    assert [v["plate"] for v in open_items] == ["BBB-2"]
    assert [v["plate"] for v in closed_items] == ["AAA-1"]
    assert client.get(f"/api/v1/sessions/{first['id']}", headers=auth()).json()["fee"] == 50
    assert client.get("/api/v1/sessions/999", headers=auth()).status_code == 404
    assert client.get("/api/v1/sessions?status=bad", headers=auth()).status_code == 400
    assert client.get("/api/v1/sessions?limit=0", headers=auth()).status_code == 400
