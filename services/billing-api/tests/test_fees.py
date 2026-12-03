from datetime import UTC, datetime, timedelta

import pytest

from app.fees import Tariff, fee_for, parked_minutes

TARIFF = Tariff("BDT", grace_minutes=10, first_hour_fee=30, extra_hour_fee=20)


@pytest.mark.parametrize(
    ("minutes", "fee"),
    [(0, 0), (10, 0), (11, 30), (60, 30), (61, 50), (120, 50), (121, 70), (24 * 60, 490)],
)
def test_fee_for(minutes, fee):
    assert fee_for(minutes, TARIFF) == fee


def test_parked_minutes_rounds_up_started_minutes():
    entered = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    assert parked_minutes(entered, entered + timedelta(seconds=1)) == 1
    assert parked_minutes(entered, entered + timedelta(minutes=95)) == 95
    assert parked_minutes(entered, entered) == 0


def test_free_tariff():
    assert fee_for(500, Tariff("BDT", 0, 0, 0)) == 0
