# Starts and stops the PROD server on working days (AWS Guideline: stop the server at the
# end of every working day and start it the next one). EventBridge Scheduler calls EC2
# directly, so no Lambda is needed. k3s and the app start by themselves when the server boots.

locals {
  # Spec section 6: Monday to Friday, 09:00 to 19:00 Dhaka time
  schedule_timezone = "Asia/Dhaka"

  # Weekday holidays with no work (project timeline). The uptime check skips these days,
  # and a one-time schedule stops the server at 09:15 as a safety net.
  holidays = toset(["2026-12-16", "2026-12-25"])

  # The one-time 09:15 stop is made only for holidays that are still ahead (09:15 Dhaka
  # is 03:15 UTC). A one-time schedule with a past date runs as soon as it is created,
  # so a rebuild would stop the new server at once.
  holiday_stops = toset([
    for day in local.holidays : day
    if timecmp("${day}T03:15:00Z", plantimestamp()) > 0
  ])

  # The server must not start on the 25 December holiday. The first start schedule ends
  # at the start of 25 December and the second one begins on 26 December (times in UTC).
  start_end_before_holiday  = "2026-12-24T18:00:00Z" # 25 Dec 00:00 Dhaka
  start_begin_after_holiday = "2026-12-25T18:00:00Z" # 26 Dec 00:00 Dhaka

  # Tagged schedule group, created by the storage layer (storage/scheduler-group.tf)
  schedule_group_name = "${local.name_prefix}-schedulegroup-server"
}

data "aws_iam_policy_document" "scheduler_trust" {
  statement {
    sid     = "SchedulerAssumeRole"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }

    # Only schedules in our own account may use this role
    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [local.account_id]
    }
  }
}

resource "aws_iam_role" "scheduler" {
  name                 = "${local.name_prefix}-role-scheduler"
  description          = "GariGhor schedules: start and stop the PROD server"
  assume_role_policy   = data.aws_iam_policy_document.scheduler_trust.json
  permissions_boundary = local.boundary_arn

  tags = {
    Name = "${local.name_prefix}-role-scheduler"
  }
}

data "aws_iam_policy_document" "scheduler" {
  statement {
    sid       = "StartStopServer"
    actions   = ["ec2:StartInstances", "ec2:StopInstances"]
    resources = [aws_instance.app.arn]
  }
}

resource "aws_iam_role_policy" "scheduler" {
  name   = "${local.name_prefix}-policy-scheduler"
  role   = aws_iam_role.scheduler.id
  policy = data.aws_iam_policy_document.scheduler.json
}

resource "aws_scheduler_schedule" "start" {
  name                         = "${local.name_prefix}-schedule-start"
  group_name                   = local.schedule_group_name
  description                  = "Start the PROD server at 09:00 on working days until 24 December"
  schedule_expression          = "cron(0 9 ? * MON-FRI *)"
  schedule_expression_timezone = local.schedule_timezone
  end_date                     = local.start_end_before_holiday

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:startInstances"
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({ InstanceIds = [aws_instance.app.id] })

    # If the call fails, try again for up to one hour
    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 5
    }
  }
}

resource "aws_scheduler_schedule" "start_after_holiday" {
  name                         = "${local.name_prefix}-schedule-start-after-holiday"
  group_name                   = local.schedule_group_name
  description                  = "Start the PROD server at 09:00 on working days from 26 December"
  schedule_expression          = "cron(0 9 ? * MON-FRI *)"
  schedule_expression_timezone = local.schedule_timezone
  start_date                   = local.start_begin_after_holiday

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:startInstances"
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({ InstanceIds = [aws_instance.app.id] })

    # If the call fails, try again for up to one hour
    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 5
    }
  }
}

resource "aws_scheduler_schedule" "stop" {
  name                         = "${local.name_prefix}-schedule-stop"
  group_name                   = local.schedule_group_name
  description                  = "Stop the PROD server at 19:00 on working days"
  schedule_expression          = "cron(0 19 ? * MON-FRI *)"
  schedule_expression_timezone = local.schedule_timezone

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:stopInstances"
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({ InstanceIds = [aws_instance.app.id] })

    # If the call fails, try again for up to one hour
    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 5
    }
  }
}

resource "aws_scheduler_schedule" "holiday_stop" {
  for_each = local.holiday_stops

  name                         = "${local.name_prefix}-schedule-holiday-${replace(each.key, "-", "")}"
  group_name                   = local.schedule_group_name
  description                  = "Stop the PROD server again at 09:15 on the ${each.key} holiday"
  schedule_expression          = "at(${each.key}T09:15:00)"
  schedule_expression_timezone = local.schedule_timezone

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:stopInstances"
    role_arn = aws_iam_role.scheduler.arn
    input    = jsonencode({ InstanceIds = [aws_instance.app.id] })

    # If the call fails, try again for up to one hour
    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 5
    }
  }
}
