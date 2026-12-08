output "vpc_id" {
  description = "ID of trainee-30243-garighor-vpc-main"
  value       = aws_vpc.main.id
}

output "public_subnet_id" {
  description = "ID of trainee-30243-garighor-subnet-public-a"
  value       = aws_subnet.public_a.id
}

output "app_security_group_id" {
  description = "ID of trainee-30243-garighor-sg-app"
  value       = aws_security_group.app.id
}

output "app_role_arn" {
  description = "ARN of trainee-30243-garighor-role-app"
  value       = aws_iam_role.app.arn
}

output "app_instance_profile_name" {
  description = "Instance profile the server uses in #659144"
  value       = aws_iam_instance_profile.app.name
}

output "app_instance_id" {
  description = "ID of trainee-30243-garighor-ec2-app-01, the SSM target"
  value       = aws_instance.app.id
}

output "app_public_ip" {
  description = "Public IP of the server; it changes at every start"
  value       = aws_instance.app.public_ip
}

output "alerts_topic_arn" {
  description = "ARN of trainee-30243-garighor-sns-alerts"
  value       = aws_sns_topic.alerts.arn
}
