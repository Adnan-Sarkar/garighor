data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "state"
    values = ["available"]
  }
}

# One server for PROD: single-node k3s installed by the shared script on first boot.
# No key pair and no port 22; administration goes through SSM Session Manager.
resource "aws_instance" "app" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  subnet_id              = aws_subnet.public_a.id
  vpc_security_group_ids = [aws_security_group.app.id]
  iam_instance_profile   = aws_iam_instance_profile.app.name
  user_data              = file("${path.module}/../../k3s/install-k3s.sh")

  # Unlimited: the server keeps full speed when its CPU credits run out, and any extra
  # credits are billed (ADR 0017, approved by the instructor on 18 December 2026)
  credit_specification {
    cpu_credits = "unlimited"
  }

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_size
    encrypted             = true
    delete_on_termination = true
  }

  # Default tags do not reach volume_tags, and the isolation policy needs Owner on the
  # volume at launch, so all five tags are set here.
  volume_tags = {
    Name        = "${local.name_prefix}-ebs-app-01"
    Owner       = "trainee-${var.trainee_id}"
    Project     = var.project
    Environment = var.environment
    CostCenter  = var.cost_center
  }

  tags = {
    Name = "${local.name_prefix}-ec2-app-01"
  }

  # A newer Ubuntu image must not replace the running server; a rebuild picks it up.
  lifecycle {
    ignore_changes = [ami]
  }
}
