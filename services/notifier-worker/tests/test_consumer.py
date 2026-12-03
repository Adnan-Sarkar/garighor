from conftest import event, publish

from app.consumer import DEAD_STREAM, GROUP, SENT_KEY, STREAM, ReceiptConsumer


def pending(redis_client):
    return redis_client.xpending(STREAM, GROUP)["pending"]


def test_receipt_is_sent_and_acknowledged(consumer, redis_fake, mailer):
    publish(redis_fake, event(1))
    assert consumer.poll(block_ms=10) == 1
    assert len(mailer.sent) == 1
    assert mailer.sent[0]["To"] == "driver@example.com"
    assert pending(redis_fake) == 0
    assert redis_fake.exists(SENT_KEY.format(1))


def test_same_invoice_twice_sends_one_email(consumer, redis_fake, mailer):
    publish(redis_fake, event(7))
    publish(redis_fake, event(7))
    consumer.poll(block_ms=10)
    assert len(mailer.sent) == 1
    assert pending(redis_fake) == 0


def test_events_published_before_the_worker_started_are_sent(redis_fake, mailer, settings):
    publish(redis_fake, event(1))
    publish(redis_fake, event(2))
    worker = ReceiptConsumer(redis_fake, mailer, settings)
    worker.ensure_group()
    worker.ensure_group()
    worker.poll(block_ms=10)
    assert [m["Subject"][-2:] for m in mailer.sent] == ["#1", "#2"]


def test_smtp_down_keeps_the_event_and_retries(consumer, redis_fake, mailer):
    mailer.down = True
    publish(redis_fake, event(3))
    consumer.poll(block_ms=10)
    assert mailer.sent == []
    assert pending(redis_fake) == 1
    mailer.down = False
    consumer.poll(block_ms=10)
    assert len(mailer.sent) == 1
    assert pending(redis_fake) == 0


def test_event_goes_to_dead_letter_after_max_attempts(consumer, redis_fake, mailer, settings):
    mailer.down = True
    publish(redis_fake, event(4))
    for _ in range(settings.max_attempts):
        consumer.poll(block_ms=10)
    assert pending(redis_fake) == 0
    dead = redis_fake.xrange(DEAD_STREAM)
    assert len(dead) == 1
    assert dead[0][1]["reason"] == "smtp"
    assert dead[0][1]["invoice_id"] == "4"


def test_invalid_event_goes_to_dead_letter_at_once(consumer, redis_fake, mailer):
    publish(redis_fake, event(5, email="broken"))
    consumer.poll(block_ms=10)
    assert mailer.sent == []
    assert pending(redis_fake) == 0
    assert redis_fake.xrange(DEAD_STREAM)[0][1]["reason"] == "invalid"
