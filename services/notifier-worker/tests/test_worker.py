from app.worker import build_status


def test_build_status_returns_ok():
    assert build_status() == {"status": "ok", "service": "notifier-worker"}