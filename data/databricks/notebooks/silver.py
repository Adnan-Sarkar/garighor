# Databricks notebook source
# Silver: typed, de-duplicated visits and invoices without plates or emails.
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from delta.tables import DeltaTable
from pyspark.sql import Window
from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "Asia/Dhaka")

dbutils.widgets.text("run_date", "")
dbutils.widgets.text("job_run_id", "")
run_date = dbutils.widgets.get("run_date") or datetime.now(ZoneInfo("Asia/Dhaka")).date().isoformat()
run_date = date.fromisoformat(run_date).isoformat()
job_run_id = dbutils.widgets.get("job_run_id")

# COMMAND ----------

# MAGIC %run ./quality

# COMMAND ----------


def ts(name):
    # "2026-12-17 17:04:01.38608+06" -> "+06:00" so the offset is always understood
    return F.try_to_timestamp(F.regexp_replace(F.col(name), r"([+-]\d{2})$", "$1:00"))


def number(name, kind):
    return F.expr(f"try_cast({name} AS {kind})")


def masked(df):
    plate = F.upper(F.trim(F.col("plate")))
    return (
        df.withColumn("plate_hash", F.when(F.length(plate) > 0, F.sha2(plate, 256)))
        .withColumn("has_email", F.coalesce(F.length(F.trim(F.col("email"))), F.lit(0)) > 0)
    )


def latest(df, key):
    order = Window.partitionBy(key).orderBy(F.col("updated_at").desc(), F.col("source_file").desc())
    return df.withColumn("n", F.row_number().over(order)).where("n = 1").drop("n")


def bronze(entity):
    return spark.table(f"workspace.garighor.bronze_{entity}").where(F.col("run_date") == F.lit(run_date).cast("date"))


# COMMAND ----------

visits = masked(bronze("visits")).select(
    number("id", "INT").alias("visit_id"),
    "plate_hash",
    "has_email",
    ts("entered_at").alias("entered_at"),
    ts("exited_at").alias("exited_at"),
    number("fee", "DECIMAL(10,2)").alias("fee"),
    number("invoice_id", "INT").alias("invoice_id"),
    "checked_in_by",
    "checked_out_by",
    ts("updated_at").alias("updated_at"),
    "source_file",
    F.col("exited_at").alias("raw_exited_at"),
    F.col("fee").alias("raw_fee"),
    F.col("invoice_id").alias("raw_invoice_id"),
)

invoices = masked(bronze("invoices")).select(
    number("id", "INT").alias("invoice_id"),
    number("session_id", "INT").alias("visit_id"),
    "plate_hash",
    "has_email",
    ts("entered_at").alias("entered_at"),
    ts("exited_at").alias("exited_at"),
    number("minutes", "INT").alias("minutes"),
    number("amount", "DECIMAL(10,2)").alias("amount"),
    "currency",
    "created_by",
    ts("created_at").alias("created_at"),
    ts("published_at").alias("published_at"),
    ts("updated_at").alias("updated_at"),
    "source_file",
    F.col("published_at").alias("raw_published_at"),
)

# COMMAND ----------

# Row rules first: a failing error rule stops the job before anything is written
run_rules("silver", {"visits": visits, "invoices": invoices}, run_date, job_run_id)

# COMMAND ----------

VISITS_DOC = {
    "visit_id": "Visit id from sessions-api, business key",
    "plate_hash": "SHA-256 of the upper-case plate, the plate itself is not stored",
    "has_email": "True when the driver gave an email for the receipt, the email itself is not stored",
    "entered_at": "Check-in time",
    "exited_at": "Check-out time, empty while the car is still parked",
    "fee": "Parking fee in BDT, empty while the car is still parked",
    "invoice_id": "Invoice id from billing-api, empty while the car is still parked",
    "checked_in_by": "User who checked the car in",
    "checked_out_by": "User who checked the car out",
    "updated_at": "Last change of the visit in sessions-api",
    "source_file": "Export file the latest version of the row came from",
}
INVOICES_DOC = {
    "invoice_id": "Invoice id from billing-api, business key",
    "visit_id": "Visit the invoice belongs to",
    "plate_hash": "SHA-256 of the upper-case plate, the plate itself is not stored",
    "has_email": "True when a receipt email was requested, the email itself is not stored",
    "entered_at": "Check-in time of the visit",
    "exited_at": "Check-out time of the visit",
    "minutes": "Billed parking minutes",
    "amount": "Invoice amount",
    "currency": "Invoice currency",
    "created_by": "User who checked the car out",
    "created_at": "When the invoice was created",
    "published_at": "When the receipt event was published, empty if not yet",
    "updated_at": "Last change of the invoice in billing-api",
    "source_file": "Export file the latest version of the row came from",
}
def describe(table, about, columns):
    spark.sql(f"COMMENT ON TABLE {table} IS '{about}'")
    for name, text in columns.items():
        spark.sql(f"ALTER TABLE {table} ALTER COLUMN {name} COMMENT '{text}'")


def merge(df, table, key):
    if not spark.catalog.tableExists(table):
        df.write.saveAsTable(table)
        return
    (
        DeltaTable.forName(spark, table).alias("t")
        .merge(df.alias("s"), f"t.{key} = s.{key}")
        .whenMatchedUpdateAll(condition="s.updated_at >= t.updated_at")
        .whenNotMatchedInsertAll()
        .execute()
    )


visits_new = latest(visits.drop("raw_exited_at", "raw_fee", "raw_invoice_id"), "visit_id")
invoices_new = latest(invoices.drop("raw_published_at"), "invoice_id")
merge(visits_new, "workspace.garighor.silver_visits", "visit_id")
merge(invoices_new, "workspace.garighor.silver_invoices", "invoice_id")
describe("workspace.garighor.silver_visits", "Cleaned visits, one row per visit, no plates or emails", VISITS_DOC)
describe("workspace.garighor.silver_invoices", "Cleaned invoices, one row per invoice, no plates or emails", INVOICES_DOC)

run_rules("silver", {"silver_visits": spark.table("workspace.garighor.silver_visits"),
                     "silver_invoices": spark.table("workspace.garighor.silver_invoices")}, run_date, job_run_id)

result = {
    "run_date": run_date,
    "silver_visits": spark.table("workspace.garighor.silver_visits").count(),
    "silver_invoices": spark.table("workspace.garighor.silver_invoices").count(),
    "loaded": {"visits": visits_new.count(), "invoices": invoices_new.count()},
}
print(json.dumps(result))
dbutils.notebook.exit(json.dumps(result))
