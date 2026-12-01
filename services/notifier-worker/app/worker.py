import logging
import os
import time

SERVICE_NAME = "notifier-worker"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(SERVICE_NAME)


def build_status():
    return {"status": "ok", "service": SERVICE_NAME}


def run(interval_seconds=None):
    interval = interval_seconds or int(os.getenv("HEARTBEAT_SECONDS", "10"))
    logger.info("%s started", SERVICE_NAME)
    while True:
        logger.info("heartbeat %s", build_status())
        time.sleep(interval)


if __name__ == "__main__":
    run()