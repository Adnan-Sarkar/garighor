# Rules are inline: the BJIT isolation policy only allows ec2:Authorize* on resources that
# already carry our Owner tag, so separate security group rule resources are denied.
# The web app is public (80 and 443 in), and the server reaches ECR, SSM, S3, CloudWatch
# and package mirrors over the internet (no NAT, no VPC endpoints).
#trivy:ignore:AWS-0107
#trivy:ignore:AWS-0104
resource "aws_security_group" "app" {
  name        = "${local.name_prefix}-sg-app"
  description = "GariGhor server: web traffic in on 80 and 443 only, no SSH"
  vpc_id      = aws_vpc.main.id

  ingress {
    description = "Web traffic in on port 80"
    protocol    = "tcp"
    from_port   = 80
    to_port     = 80
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "Web traffic in on port 443"
    protocol    = "tcp"
    from_port   = 443
    to_port     = 443
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Outbound traffic on port 80"
    protocol    = "tcp"
    from_port   = 80
    to_port     = 80
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Outbound traffic on port 443"
    protocol    = "tcp"
    from_port   = 443
    to_port     = 443
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${local.name_prefix}-sg-app"
  }
}
