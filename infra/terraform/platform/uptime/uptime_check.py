"""Checks the PROD site from outside the server and reports the result to CloudWatch.

Runs every 5 minutes in working hours. A CloudWatch alarm on SiteUp emails the alerts
topic, so the owner hears about a problem even when the server and Grafana are down.
"""

import http.client
import ssl
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import boto3

# Filled in by Terraform (templatefile in monitoring.tf)
INSTANCE_ID = "${instance_id}"
NAMESPACE = "${namespace}"
HOLIDAY_LIST = "${holidays}"
DAY_START = int("${day_start}")
DAY_END = int("${day_end}")
HOLIDAYS = set(HOLIDAY_LIST.split(","))
STARTUP_GRACE_MINUTES = 15
TIMEOUT_SECONDS = 10

# What a healthy site answers: the web app page, and the visits API asking for a sign-in
CHECKS = [("/", 200), ("/api/v1/sessions", 401)]

# The site has its own certificate, not one from a public authority, so the check encrypts
# the connection but does not verify who signed the certificate.
TLS = ssl.create_default_context()
TLS.check_hostname = False
TLS.verify_mode = ssl.CERT_NONE

ec2 = boto3.client("ec2")
cloudwatch = boto3.client("cloudwatch")


def status_of(address, path):
    """HTTP status of one page (0 when there is no answer) and the time it took in ms."""
    started = time.monotonic()
    # nosemgrep: python.lang.security.audit.httpsconnection-detected.httpsconnection-detected
    connection = http.client.HTTPSConnection(address, 443, timeout=TIMEOUT_SECONDS, context=TLS)
    try:
        connection.request("GET", path)
        status = connection.getresponse().status
    except OSError:
        status = 0
    finally:
        connection.close()
    return status, (time.monotonic() - started) * 1000


def report(site_up, response_ms=None):
    metrics = [{"MetricName": "SiteUp", "Value": site_up, "Unit": "Count"}]
    if response_ms is not None:
        metrics.append({"MetricName": "ResponseTime", "Value": response_ms, "Unit": "Milliseconds"})
    for metric in metrics:
        metric["Dimensions"] = [{"Name": "Environment", "Value": "prod"}]
    cloudwatch.put_metric_data(Namespace=NAMESPACE, MetricData=metrics)


def server_should_run(now):
    """True in working hours, after the server has had 20 minutes to start."""
    if now.weekday() >= 5 or now.strftime("%Y-%m-%d") in HOLIDAYS:
        return False
    if now.hour == DAY_START and now.minute < 20:
        return False
    return DAY_START <= now.hour < DAY_END


def handler(event, context):
    now = datetime.now(ZoneInfo("Asia/Dhaka"))
    instance = ec2.describe_instances(InstanceIds=[INSTANCE_ID])["Reservations"][0]["Instances"][0]
    state = instance["State"]["Name"]

    if state != "running":
        # Stopped by the schedule is normal; stopped in working hours is not
        if server_should_run(now):
            report(0)
            return {"result": "server not running", "state": state}
        return {"result": "skipped, planned stop", "state": state}

    minutes_up = (datetime.now(instance["LaunchTime"].tzinfo) - instance["LaunchTime"]).total_seconds() / 60
    if minutes_up < STARTUP_GRACE_MINUTES:
        return {"result": "skipped, server is starting", "minutes_up": round(minutes_up)}

    address = instance.get("PublicIpAddress")
    if not address:
        report(0)
        return {"result": "server has no public address"}

    results = []
    slowest = 0.0
    for path, expected in CHECKS:
        status, elapsed = status_of(address, path)
        results.append({"path": path, "status": status, "expected": expected, "ms": round(elapsed)})
        slowest = max(slowest, elapsed)

    site_up = 1 if all(r["status"] == r["expected"] for r in results) else 0
    report(site_up, slowest)
    return {"result": "up" if site_up else "down", "checks": results}
