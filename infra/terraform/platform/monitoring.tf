# Monitoring from outside the server (ADR 0006). Prometheus and Grafana run on the server,
# so they go quiet when the server itself fails. These AWS checks keep working then and
# email the same alerts topic.
#   - EC2 alarms: the server fails its status check, or AWS bills extra CPU credits.
#   - Uptime check: a small Lambda opens the site every 5 minutes in working hours.

locals {
  uptime_name      = "${local.name_prefix}-lambda-uptime"
  uptime_namespace = "GariGhor/Uptime"

  # Same working hours as the start and stop schedules in scheduler.tf
  work_day_start = 9
  work_day_end   = 19

  alarm_actions = [aws_sns_topic.alerts.arn]
}

# --- Alarms on the server -------------------------------------------------------------

resource "aws_cloudwatch_metric_alarm" "server_status" {
  alarm_name        = "${local.name_prefix}-alarm-server-status"
  alarm_description = "The GariGhor PROD server failed its AWS health check. The parking site and its dashboards may be unreachable. AWS checks this from outside the server."

  namespace           = "AWS/EC2"
  metric_name         = "StatusCheckFailed"
  dimensions          = { InstanceId = aws_instance.app.id }
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  # No data while the server is stopped by the schedule, which is normal
  treat_missing_data = "notBreaching"

  alarm_actions = local.alarm_actions
  ok_actions    = local.alarm_actions

  tags = { Name = "${local.name_prefix}-alarm-server-status" }
}

resource "aws_cloudwatch_metric_alarm" "cpu_credits_charged" {
  alarm_name        = "${local.name_prefix}-alarm-cpu-credits-charged"
  alarm_description = "The GariGhor PROD server used more CPU than its earned credits cover, and AWS is billing the extra credits (unlimited mode, ADR 0017). Check what used the CPU."

  namespace           = "AWS/EC2"
  metric_name         = "CPUSurplusCreditsCharged"
  dimensions          = { InstanceId = aws_instance.app.id }
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
  treat_missing_data  = "notBreaching"

  alarm_actions = local.alarm_actions
  ok_actions    = local.alarm_actions

  tags = { Name = "${local.name_prefix}-alarm-cpu-credits-charged" }
}

# --- Uptime check from outside ----------------------------------------------------------

data "archive_file" "uptime" {
  type        = "zip"
  output_path = "${path.module}/.build/uptime_check.zip"

  source {
    filename = "uptime_check.py"
    content = templatefile("${path.module}/uptime/uptime_check.py", {
      instance_id = aws_instance.app.id
      namespace   = local.uptime_namespace
      holidays    = join(",", sort(local.holidays))
      day_start   = local.work_day_start
      day_end     = local.work_day_end
    })
  }
}

data "aws_iam_policy_document" "uptime_trust" {
  statement {
    sid     = "LambdaAssumeRole"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "uptime" {
  name                 = "${local.name_prefix}-role-uptime"
  description          = "GariGhor uptime check: read the server state and report to CloudWatch"
  assume_role_policy   = data.aws_iam_policy_document.uptime_trust.json
  permissions_boundary = local.boundary_arn

  tags = { Name = "${local.name_prefix}-role-uptime" }
}

data "aws_iam_policy_document" "uptime" {
  # DescribeInstances cannot be limited to one instance
  statement {
    sid       = "ReadServerState"
    actions   = ["ec2:DescribeInstances"]
    resources = ["*"]
  }

  # PutMetricData has no resource; the namespace condition keeps it to our own metrics
  statement {
    sid       = "ReportResult"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = [local.uptime_namespace]
    }
  }

  statement {
    sid       = "WriteLogs"
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["${aws_cloudwatch_log_group.uptime.arn}:*"]
  }
}

resource "aws_iam_role_policy" "uptime" {
  name   = "${local.name_prefix}-policy-uptime"
  role   = aws_iam_role.uptime.id
  policy = data.aws_iam_policy_document.uptime.json
}

# Encrypted with the CloudWatch Logs service key: the trainee boundary allows no KMS
# actions, so a customer managed key cannot be used (same as storage/logs.tf).
#trivy:ignore:AWS-0017
resource "aws_cloudwatch_log_group" "uptime" { # nosemgrep: terraform.aws.security.aws-cloudwatch-log-group-unencrypted.aws-cloudwatch-log-group-unencrypted
  name              = "/trainee-${var.trainee_id}/${var.project}/uptime-check"
  retention_in_days = 7

  tags = { Name = "/trainee-${var.trainee_id}/${var.project}/uptime-check" }
}

# No X-Ray tracing: it needs xray:PutTraceSegments, which the trainee boundary does not
# allow. The result of every run is in CloudWatch metrics and logs (ADR 0011).
#trivy:ignore:AWS-0066
resource "aws_lambda_function" "uptime" { # nosemgrep: terraform.aws.security.aws-lambda-x-ray-tracing-not-active.aws-lambda-x-ray-tracing-not-active
  function_name    = local.uptime_name
  description      = "Checks the GariGhor PROD site from outside every 5 minutes in working hours"
  role             = aws_iam_role.uptime.arn
  runtime          = "python3.13"
  handler          = "uptime_check.handler"
  filename         = data.archive_file.uptime.output_path
  source_code_hash = data.archive_file.uptime.output_base64sha256
  timeout          = 30
  memory_size      = 128

  # Log group under the trainee prefix, which the boundary allows
  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.uptime.name
  }

  tags = { Name = local.uptime_name }
}

data "aws_iam_policy_document" "scheduler_uptime" {
  statement {
    sid       = "RunUptimeCheck"
    actions   = ["lambda:InvokeFunction"]
    resources = [aws_lambda_function.uptime.arn]
  }
}

resource "aws_iam_role_policy" "scheduler_uptime" {
  name   = "${local.name_prefix}-policy-scheduler-uptime"
  role   = aws_iam_role.scheduler.id
  policy = data.aws_iam_policy_document.scheduler_uptime.json
}

resource "aws_scheduler_schedule" "uptime" {
  name                         = "${local.name_prefix}-schedule-uptime"
  group_name                   = local.schedule_group_name
  description                  = "Check the PROD site from outside every 5 minutes in working hours"
  schedule_expression          = "cron(0/5 ${local.work_day_start}-${local.work_day_end - 1} ? * MON-FRI *)"
  schedule_expression_timezone = local.schedule_timezone

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.uptime.arn
    role_arn = aws_iam_role.scheduler.arn

    # A missed check is not retried: the next one comes 5 minutes later
    retry_policy {
      maximum_event_age_in_seconds = 300
      maximum_retry_attempts       = 0
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "site_down" {
  alarm_name        = "${local.name_prefix}-alarm-site-down"
  alarm_description = "The GariGhor parking site does not answer from the internet, checked from outside the server. Gate staff and the owner cannot use it. This alarm works even when the server and its dashboards are down."

  namespace           = local.uptime_namespace
  metric_name         = "SiteUp"
  dimensions          = { Environment = "prod" }
  statistic           = "Minimum"
  period              = 300
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "LessThanThreshold"
  # No data outside working hours, when the check does not run
  treat_missing_data = "notBreaching"

  alarm_actions = local.alarm_actions
  ok_actions    = local.alarm_actions

  tags = { Name = "${local.name_prefix}-alarm-site-down" }
}

resource "aws_cloudwatch_metric_alarm" "uptime_check_failing" {
  alarm_name        = "${local.name_prefix}-alarm-uptime-check-failing"
  alarm_description = "The outside uptime check of the GariGhor site itself is failing, so a site outage might not be reported. Check its logs in /trainee-${var.trainee_id}/${var.project}/uptime-check."

  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = aws_lambda_function.uptime.function_name }
  statistic           = "Sum"
  period              = 900
  evaluation_periods  = 1
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  alarm_actions = local.alarm_actions

  tags = { Name = "${local.name_prefix}-alarm-uptime-check-failing" }
}
