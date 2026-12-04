resource "aws_s3_bucket" "data_raw" {
  bucket        = "trainee-30243-garighor-s3-data-raw"
  force_destroy = true

  tags = {
    Name = "trainee-30243-garighor-s3-data-raw"
  }
}

resource "aws_s3_bucket_public_access_block" "data_raw" {
  bucket                  = aws_s3_bucket.data_raw.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "data_raw" {
  bucket = aws_s3_bucket.data_raw.id

  versioning_configuration {
    status = "Enabled"
  }
}

# AWS-managed key by design: no customer-managed KMS key is created (ADR 0005)
#trivy:ignore:AWS-0132
resource "aws_s3_bucket_server_side_encryption_configuration" "data_raw" {
  bucket = aws_s3_bucket.data_raw.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
    bucket_key_enabled = true
  }
}

output "data_raw_bucket" {
  value = aws_s3_bucket.data_raw.bucket
}
