# Starts and stops the PROD server on working days (AWS Guideline: stop the server at the
# end of every working day and start it the next one). EventBridge Scheduler calls EC2
# directly, so no Lambda is needed. k3s and the app start by themselves when the server boots.

locals {
  # Spec section 6: Monday to Friday, 09:00 to 19:00 Dhaka time
  schedule_timezone = "Asia/Dhaka"

  # Weekday holidays with no work (project timeline). The start schedule still runs on
  # these days, so a one-time schedule stops the server again at 09:15.
  holidays = toset(["2026-12-16", "2026-12-25"])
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

# A schedule cannot carry tags, but its group can, so both schedules live in our own
# tagged group instead of the untagged "default" group.
resource "aws_scheduler_schedule_group" "server" {
  name = "${local.name_prefix}-schedulegroup-server"

  tags = {
    Name = "${local.name_prefix}-schedulegroup-server"
  }
}

resource "aws_scheduler_schedule" "start" {
  name                         = "${local.name_prefix}-schedule-start"
  group_name                   = aws_scheduler_schedule_group.server.name
  description                  = "Start the PROD server at 09:00 on working days"
  schedule_expression          = "cron(0 9 ? * MON-FRI *)"
  schedule_expression_timezone = local.schedule_timezone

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
  group_name                   = aws_scheduler_schedule_group.server.name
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
  for_each = local.holidays

  name                         = "${local.name_prefix}-schedule-holiday-${replace(each.key, "-", "")}"
  group_name                   = aws_scheduler_schedule_group.server.name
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
