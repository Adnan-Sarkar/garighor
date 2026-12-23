# Schedule group for the PROD server schedules (ADR 0010).
# A schedule cannot carry tags, but its group can, so the start and stop schedules in
# platform/scheduler.tf live in this tagged group instead of the untagged "default" group.
# It lives in the storage layer because deleting a group needs scheduler:DeleteSchedule
# on every schedule in it (schedule/<group>/*), which the trainee access policy did not
# allow when this was built. Kept here, a rebuild of platform/ never has to delete it.

resource "aws_scheduler_schedule_group" "server" {
  name = "${local.name_prefix}-schedulegroup-server"

  tags = {
    Name = "${local.name_prefix}-schedulegroup-server"
  }
}
