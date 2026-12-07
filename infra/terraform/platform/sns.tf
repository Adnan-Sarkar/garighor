# Not encrypted at rest on purpose: CloudWatch alarms cannot publish to a topic that uses
# the AWS-managed key aws/sns, and no customer-managed key is created (ADR 0005).
# Alert messages carry no secrets.
#trivy:ignore:AWS-0095
resource "aws_sns_topic" "alerts" {
  name = "${local.name_prefix}-sns-alerts"

  tags = {
    Name = "${local.name_prefix}-sns-alerts"
  }
}

resource "aws_sns_topic_subscription" "alerts_email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}
