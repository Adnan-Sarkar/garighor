locals {
  name_prefix = "trainee-${var.trainee_id}-${var.project}"

  buckets = {
    backup   = "${local.name_prefix}-s3-backup"
    data-raw = "${local.name_prefix}-s3-data-raw"
  }
}
