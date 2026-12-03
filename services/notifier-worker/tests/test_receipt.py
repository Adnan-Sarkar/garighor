import pytest
from conftest import event

from app.receipt import InvalidEvent, build_receipt, duration_text

FROM = "GariGhor Parking <receipts@garighor.local>"


def test_receipt_has_the_visit_details():
    message = build_receipt(event(), FROM, "Asia/Dhaka")
    body = message.get_content()
    assert message["To"] == "driver@example.com"
    assert message["Subject"] == "Your GariGhor parking receipt #1"
    assert message["Message-ID"].endswith("@garighor.local>")
    assert "DHA 11-2233" in body
    assert "03 Dec 2026, 10:25" in body
    assert "03 Dec 2026, 12:00" in body
    assert "1 h 35 min" in body
    assert "50 BDT (cash at the gate)" in body


@pytest.mark.parametrize(
    ("minutes", "text"), [(0, "0 min"), (45, "45 min"), (60, "1 h"), (61, "1 h 1 min"), (1440, "24 h")]
)
def test_duration_text(minutes, text):
    assert duration_text(minutes) == text


@pytest.mark.parametrize(
    "fields",
    [
        event(email=""),
        event(email="not-an-email"),
        event(email="a@b.com\r\nBcc: someone@else.com"),
        event(amount="ten"),
        event(exited_at="yesterday"),
    ],
)
def test_bad_events_are_refused(fields):
    with pytest.raises(InvalidEvent):
        build_receipt(fields, FROM, "Asia/Dhaka")
