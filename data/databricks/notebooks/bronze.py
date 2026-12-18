# Databricks notebook source
# Bronze: load the day's raw CSV files from the volume as they are (all text).
import json
from datetime import date, datetime
from zoneinfo import ZoneInfo

from pyspark.sql import functions as F
from pyspark.sql.types import LongType, StringType, StructField, StructType

RAW = "/Volumes/workspace/garighor/raw"
COLUMNS = {
    "visits": ["id", "plate", "email", "entered_at", "exited_at", "fee", "invoice_id",
               "checked_in_by", "checked_out_by", "updated_at"],
    "invoices": ["id", "session_id", "plate", "email", "entered_at", "exited_at", "minutes", "amount",
                 "currency", "created_by", "created_at", "published_at", "updated_at"],
}
DOCS = {
    "visits": "Raw visit rows from the daily export files, loaded as text without changes",
    "invoices": "Raw invoice rows from the daily export files, loaded as text without changes",
}
LOAD_COLUMNS = {
    "source_file": "Volume path of the CSV file the row came from",
    "run_date": "Export day the file belongs to (date folder in the volume)",
    "loaded_at": "When this row was loaded into bronze",
}


def describe(table, about, columns):
    spark.sql(f"COMMENT ON TABLE {table} IS '{about}'")
    for name, text in columns.items():
        spark.sql(f"ALTER TABLE {table} ALTER COLUMN {name} COMMENT '{text}'")


dbutils.widgets.text("run_date", "")
dbutils.widgets.text("job_run_id", "")
run_date = dbutils.widgets.get("run_date") or datetime.now(ZoneInfo("Asia/Dhaka")).date().isoformat()
run_date = date.fromisoformat(run_date).isoformat()
job_run_id = dbutils.widgets.get("job_run_id")

# COMMAND ----------

# MAGIC %run ./quality

# COMMAND ----------

stats = []
for entity, columns in COLUMNS.items():
    folder = f"{RAW}/{entity}/date={run_date}/"
    try:
        files = sorted(f.path for f in dbutils.fs.ls(folder) if f.name.endswith(".csv"))
    except Exception:
        files = []
    if not files:
        stats.append((entity, 0, 0, 0))
        continue

    schema = StructType([StructField(name, StringType()) for name in columns])
    raw = spark.read.option("header", "true").option("enforceSchema", "false").schema(schema).csv(files)
    bronze = (
        raw.withColumn("source_file", F.col("_metadata.file_path"))
        .withColumn("run_date", F.lit(run_date).cast("date"))
        .withColumn("loaded_at", F.current_timestamp())
    )

    table = f"workspace.garighor.bronze_{entity}"
    if spark.catalog.tableExists(table):
        bronze.write.mode("overwrite").option("replaceWhere", f"run_date = '{run_date}'").saveAsTable(table)
    else:
        bronze.write.saveAsTable(table)
    columns_doc = {name: f"Export column {name}, raw text" for name in columns}
    describe(table, DOCS[entity], {**columns_doc, **LOAD_COLUMNS})

    file_rows = raw.count()
    table_rows = spark.table(table).where(F.col("run_date") == F.lit(run_date).cast("date")).count()
    stats.append((entity, len(files), file_rows, table_rows))

# COMMAND ----------

load_schema = StructType([StructField("entity", StringType()), StructField("files", LongType()),
                          StructField("file_rows", LongType()), StructField("table_rows", LongType())])
load = spark.createDataFrame(stats, load_schema)
run_rules("bronze", {"load": load}, run_date, job_run_id)

result = {"run_date": run_date, **{e: {"files": f, "file_rows": fr, "table_rows": tr} for e, f, fr, tr in stats}}
print(json.dumps(result))
dbutils.notebook.exit(json.dumps(result))
