import math
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Tariff:
    currency: str
    grace_minutes: int
    first_hour_fee: int
    extra_hour_fee: int


def parked_minutes(entered_at: datetime, exited_at: datetime) -> int:
    seconds = (exited_at - entered_at).total_seconds()
    return max(0, math.ceil(seconds / 60))


def fee_for(minutes: int, tariff: Tariff) -> int:
    if minutes <= tariff.grace_minutes:
        return 0
    hours = math.ceil(minutes / 60)
    return tariff.first_hour_fee + (hours - 1) * tariff.extra_hour_fee
