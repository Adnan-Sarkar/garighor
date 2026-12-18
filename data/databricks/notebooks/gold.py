# Databricks notebook source
# Gold: daily and hourly site numbers for the report, rebuilt from silver.
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "Asia/Dhaka")

dbutils.widgets.text("run_date", "")
dbutils.widgets.text("site_capacity", "50")
dbutils.widgets.text("job_run_id", "")
run_date = dbutils.widgets.get("run_date") or datetime.now(ZoneInfo("Asia/Dhaka")).date().isoformat()
run_date = date.fromisoformat(run_date).isoformat()
job_run_id = dbutils.widgets.get("job_run_id")
capacity = int(dbutils.widgets.get("site_capacity"))
if capacity <= 0:
    raise ValueError(f"site_capacity must be above 0, got {capacity}")

# COMMAND ----------

# MAGIC %run ./quality

# COMMAND ----------

visits = spark.table("workspace.garighor.silver_visits")
invoices = spark.table("workspace.garighor.silver_invoices")


def day(name):
    return F.to_date(F.try_to_timestamp(F.regexp_replace(F.col(name), r"([+-]\d{2})$", "$1:00")))


# COMMAND ----------

# Days touched by this run's files, plus the run date itself
run = F.col("run_date") == F.lit(run_date).cast("date")
bronze_visits = spark.table("workspace.garighor.bronze_visits").where(run)
bronze_invoices = spark.table("workspace.garighor.bronze_invoices").where(run)
days = (
    bronze_visits.select(day("entered_at").alias("report_date"))
    .union(bronze_visits.select(day("exited_at")))
    .union(bronze_invoices.select(day("created_at")))
    .union(spark.range(1).select(F.lit(run_date).cast("date")))
    .where("report_date IS NOT NULL")
    .distinct()
)
day_list = sorted(r.report_date.isoformat() for r in days.collect())

# COMMAND ----------

hours = (
    days.withColumn("hour", F.explode(F.sequence(F.lit(0), F.lit(23))))
    .withColumn("hour_start", F.expr("timestampadd(HOUR, hour, CAST(report_date AS TIMESTAMP))"))
    .withColumn("hour_end", F.expr("timestampadd(HOUR, 1, hour_start)"))
)
seen = F.col("visit_id").isNotNull()
hourly = (
    hours.join(
        visits,
        (visits.entered_at < hours.hour_end) & (visits.exited_at.isNull() | (visits.exited_at >= hours.hour_start)),
        "left",
    )
    .groupBy("report_date", "hour")
    .agg(
        F.count(F.when(seen & (F.col("entered_at") >= F.col("hour_start")), 1)).alias("entries"),
        F.count(F.when(seen & (F.col("exited_at") < F.col("hour_end")), 1)).alias("exits"),
        F.count(F.when(seen & (F.col("exited_at").isNull() | (F.col("exited_at") >= F.col("hour_end"))), 1)).alias(
            "cars_parked"
        ),
    )
    .withColumn("occupancy_pct", F.round(F.col("cars_parked") * 100 / F.lit(capacity), 1))
)

entries = visits.groupBy(F.to_date("entered_at").alias("report_date")).agg(F.count("*").alias("entries"))
exits = visits.where("exited_at IS NOT NULL").groupBy(F.to_date("exited_at").alias("report_date")).agg(
    F.count("*").alias("exits")
)
billed = invoices.groupBy(F.to_date("created_at").alias("report_date")).agg(
    F.count("*").alias("invoices"),
    F.sum("amount").alias("revenue_bdt"),
    F.round(F.avg("minutes"), 1).alias("avg_stay_minutes"),
    F.count(F.when(F.col("has_email"), 1)).alias("receipts_emailed"),
)
peak = hourly.groupBy("report_date").agg(
    F.max("cars_parked").alias("peak_cars_parked"),
    F.round(F.avg("occupancy_pct"), 1).alias("avg_occupancy_pct"),
)

daily = (
    days.join(entries, "report_date", "left")
    .join(exits, "report_date", "left")
    .join(billed, "report_date", "left")
    .join(peak, "report_date", "left")
    .fillna(0, ["entries", "exits", "invoices", "revenue_bdt", "receipts_emailed", "peak_cars_parked",
                "avg_occupancy_pct"])
    .withColumn("site_capacity", F.lit(capacity))
    .withColumn("peak_occupancy_pct", F.round(F.col("peak_cars_parked") * 100 / F.lit(capacity), 1))
    .withColumn("built_at", F.current_timestamp())
)

# COMMAND ----------

hourly_totals = hourly.groupBy("report_date").agg(
    F.sum("entries").alias("hourly_entries"), F.sum("exits").alias("hourly_exits")
)
invoice_vs_visit = (
    invoices.alias("i")
    .join(visits.alias("v"), F.col("i.visit_id") == F.col("v.visit_id"))
    .where("v.fee IS NOT NULL")
    .select("i.invoice_id", "i.amount", "v.fee")
)
run_rules(
    "gold",
    {
        "daily": daily,
        "daily_vs_hourly": daily.join(hourly_totals, "report_date"),
        "invoice_vs_visit": invoice_vs_visit,
        "hourly": hourly,
    },
    run_date,
    job_run_id,
)

# COMMAND ----------

DAILY_DOC = {
    "report_date": "Day of the report (Asia/Dhaka)",
    "entries": "Cars checked in on the day",
    "exits": "Cars checked out on the day",
    "invoices": "Invoices created on the day",
    "revenue_bdt": "Sum of invoice amounts on the day, BDT",
    "avg_stay_minutes": "Average billed minutes of the day invoices",
    "receipts_emailed": "Invoices where the driver asked for an email receipt",
    "peak_cars_parked": "Highest number of cars parked at the end of any hour of the day",
    "site_capacity": "Parking spots used for the occupancy figures",
    "peak_occupancy_pct": "peak_cars_parked as a percentage of site_capacity",
    "avg_occupancy_pct": "Average of the 24 hourly occupancy figures of the day",
    "built_at": "When this row was built",
}
HOURLY_DOC = {
    "report_date": "Day of the report (Asia/Dhaka)",
    "hour": "Hour of the day, 0 to 23",
    "entries": "Cars checked in during the hour",
    "exits": "Cars checked out during the hour",
    "cars_parked": "Cars parked at the end of the hour",
    "occupancy_pct": "cars_parked as a percentage of site_capacity",
}
def describe(table, about, columns):
    spark.sql(f"COMMENT ON TABLE {table} IS '{about}'")
    for name, text in columns.items():
        spark.sql(f"ALTER TABLE {table} ALTER COLUMN {name} COMMENT '{text}'")


where = "report_date IN ({})".format(", ".join(f"DATE'{d}'" for d in day_list))
for df, table in ((daily, "workspace.garighor.gold_daily_summary"), (hourly, "workspace.garighor.gold_hourly")):
    if spark.catalog.tableExists(table):
        df.write.mode("overwrite").option("replaceWhere", where).option("mergeSchema", "true").saveAsTable(table)
    else:
        df.write.saveAsTable(table)

describe("workspace.garighor.gold_daily_summary", "Daily parking report, one row per day", DAILY_DOC)
describe("workspace.garighor.gold_hourly", "Hourly cars and occupancy, one row per day and hour", HOURLY_DOC)

summary = spark.table("workspace.garighor.gold_daily_summary").where(F.col("report_date") == F.lit(run_date).cast("date"))
display(summary.drop("built_at"))

row = summary.first()
result = {k: (str(v) if v is not None and not isinstance(v, (int, float)) else v)
          for k, v in row.asDict().items() if k != "built_at"}
print(json.dumps(result))
dbutils.notebook.exit(json.dumps(result))
