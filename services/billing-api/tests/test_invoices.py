import time
from datetime import UTC, datetime, timedelta

import pytest
from conftest import auth, make_token, visit
from redis import RedisError

INVOICES = "/api/v1/invoices"


def test_invoice_is_created_with_the_fee(client):
    response = client.post(INVOICES, json=visit(minutes=95), headers=auth())
    assert response.status_code == 201
    body = response.json()
    assert body["minutes"] == 95
    assert body["amount"] == 50
    assert body["currency"] == "BDT"
    assert body["session_id"] == 1


def wait_for(condition, seconds=2.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return condition()


def test_same_visit_returns_the_same_invoice(client, redis_fake):
    first = client.post(INVOICES, json=visit(), headers=auth())
    second = client.post(INVOICES, json=visit(), headers=auth())
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert wait_for(lambda: len(redis_fake.entries) == 1)
    time.sleep(0.2)
    assert len(redis_fake.entries) == 1


def test_event_is_published_right_after_check_out(client, redis_fake):
    client.post(INVOICES, json=visit(email=" Driver@Example.com "), headers=auth())
    assert wait_for(lambda: len(redis_fake.entries) == 1)
    stream, fields = redis_fake.entries[0]
    assert stream == "invoice.paid"
    assert fields["email"] == "driver@example.com"
    assert fields["amount"] == "50"
    assert fields["invoice_id"] == "1"


def test_no_event_without_email(client, store, redis_fake):
    client.post(INVOICES, json=visit(email=None), headers=auth())
    time.sleep(0.2)
    assert redis_fake.entries == []
    assert store.count_pending() == 0


def test_redis_down_keeps_the_event_for_later(client, store, redis_fake):
    redis_fake.down = True
    assert client.post(INVOICES, json=visit(), headers=auth()).status_code == 201
    with pytest.raises(RedisError):
        client.app.state.publisher.publish_pending()
    assert store.count_pending() == 1
    assert "parking_invoice_events_pending 1.0" in client.get("/metrics").text
    redis_fake.down = False
    client.app.state.publisher.wake()
    assert wait_for(lambda: store.count_pending() == 0)
    assert len(redis_fake.entries) == 1
    assert wait_for(lambda: "parking_invoice_events_pending 0.0" in client.get("/metrics").text)


def test_exit_before_entry_is_refused(client):
    body = visit()
    body["entered_at"], body["exited_at"] = body["exited_at"], body["entered_at"]
    response = client.post(INVOICES, json=body, headers=auth())
    assert response.status_code == 400
    assert response.json() == {"error": "Exit time is before entry time"}


def test_time_without_timezone_is_refused(client):
    body = visit()
    body["entered_at"] = "2026-12-03T08:00:00"
    assert client.post(INVOICES, json=body, headers=auth()).status_code == 400


def test_bad_session_id_is_refused(client):
    body = visit()
    body["session_id"] = 0
    assert client.post(INVOICES, json=body, headers=auth()).status_code == 400


def test_token_is_required(client):
    assert client.post(INVOICES, json=visit()).status_code == 401
    bad = make_token(issuer="someone-else")
    assert client.post(INVOICES, json=visit(), headers={"Authorization": f"Bearer {bad}"}).status_code == 401


def test_owner_sees_the_day(client):
    client.post(INVOICES, json=visit(session_id=1, minutes=95), headers=auth())
    client.post(INVOICES, json=visit(session_id=2, minutes=30), headers=auth())
    items = client.get(INVOICES, headers=auth("owner")).json()
    assert [i["session_id"] for i in items["items"]] == [2, 1]
    summary = client.get(f"{INVOICES}/summary?date=2026-12-03", headers=auth("owner")).json()
    assert summary == {"date": "2026-12-03", "currency": "BDT", "invoices": 2, "revenue": 80, "average_minutes": 63}


def test_caretaker_cannot_see_revenue(client):
    assert client.get(INVOICES, headers=auth()).status_code == 403
    assert client.get(f"{INVOICES}/summary", headers=auth()).status_code == 403


def test_bad_date_is_refused(client):
    assert client.get(f"{INVOICES}?date=03-12-2026", headers=auth("owner")).status_code == 400


def test_owner_sees_revenue_per_day(client):
    client.post(INVOICES, json=visit(session_id=1, minutes=95), headers=auth())
    client.post(INVOICES, json=visit(session_id=2, minutes=30), headers=auth())
    today = datetime.now(UTC).date()
    start, end = today - timedelta(days=30), today + timedelta(days=1)
    body = client.get(f"{INVOICES}/daily?from={start}&to={end}", headers=auth("owner")).json()
    assert body["currency"] == "BDT"
    assert body["items"] == [{"date": str(today), "invoices": 2, "revenue": 80}]


def test_revenue_range_is_checked(client):
    daily = f"{INVOICES}/daily"
    assert client.get(f"{daily}?from=2026-12-01&to=2026-12-03", headers=auth()).status_code == 403
    assert client.get(f"{daily}?from=2026-12-03&to=2026-12-01", headers=auth("owner")).status_code == 400
    assert client.get(f"{daily}?from=2025-01-01&to=2026-12-31", headers=auth("owner")).status_code == 400
    assert client.get(f"{daily}?from=2026-12-01", headers=auth("owner")).status_code == 400
    assert client.get(f"{daily}?from=2026-01-01&to=2026-12-31", headers=auth("owner")).status_code == 200
