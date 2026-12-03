import smtplib

import fakeredis
import pytest

from app.config import Settings
from app.consumer import STREAM, ReceiptConsumer


class FakeMailer:
    def __init__(self):
        self.sent = []
        self.down = False

    def send(self, message):
        if self.down:
            raise smtplib.SMTPServerDisconnected("smtp down")
        self.sent.append(message)


def event(invoice_id=1, email="driver@example.com", **extra):
    fields = {
        "invoice_id": str(invoice_id),
        "session_id": str(invoice_id + 100),
        "plate": "DHA 11-2233",
        "email": email,
        "entered_at": "2026-12-03T04:25:00+00:00",
        "exited_at": "2026-12-03T06:00:00+00:00",
        "minutes": "95",
        "amount": "50",
        "currency": "BDT",
    }
    fields.update(extra)
    return fields


@pytest.fixture
def settings():
    return Settings(
        redis_host="127.0.0.1",
        redis_port=6379,
        redis_password="unused",
        smtp_host="127.0.0.1",
        smtp_port=1025,
        smtp_username="",
        smtp_password="",
        smtp_starttls=False,
        mail_from="GariGhor Parking <receipts@garighor.local>",
        site_timezone="Asia/Dhaka",
        consumer_name="test-worker",
        max_attempts=3,
        retry_after_seconds=0,
        health_host="127.0.0.1",
        health_port=0,
        log_level="WARNING",
    )


@pytest.fixture
def redis_fake():
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture
def mailer():
    return FakeMailer()


@pytest.fixture
def consumer(redis_fake, mailer, settings):
    worker = ReceiptConsumer(redis_fake, mailer, settings)
    worker.ensure_group()
    return worker


def publish(redis_client, fields):
    return redis_client.xadd(STREAM, fields)
