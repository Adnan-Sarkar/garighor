# Databricks notebook source
import json

from pyspark.sql import functions as F

run_date = dbutils.widgets.get("run_date")
expected_rows = int(dbutils.widgets.get("expected_rows"))
source_dir = f"/Volumes/workspace/garighor/raw/visits/date={run_date}/"
table = "workspace.garighor.bronze_visits"

raw = spark.read.option("header", "true").csv(source_dir)
file_rows = raw.count()

bronze = (
    raw.withColumn("source_file", F.col("_metadata.file_path"))
    .withColumn("run_date", F.lit(run_date).cast("date"))
    .withColumn("loaded_at", F.current_timestamp())
)

if spark.catalog.tableExists(table):
    bronze.write.mode("overwrite").option("replaceWhere", f"run_date = '{run_date}'").saveAsTable(table)
else:
    bronze.write.saveAsTable(table)

table_rows = spark.table(table).where(F.col("run_date") == F.lit(run_date).cast("date")).count()
result = {"run_date": run_date, "expected_rows": expected_rows, "file_rows": file_rows, "table_rows": table_rows}
print(json.dumps(result))

if file_rows == 0 or table_rows != file_rows or (expected_rows >= 0 and expected_rows != file_rows):
    raise ValueError(f"Row counts do not match: {result}")

dbutils.notebook.exit(json.dumps(result))
