# Databricks notebook source
# Data quality rulebook: runs the rules from ../rules/data_quality_rules.json
# and appends every result to workspace.garighor.dq_check_results.
import json
from datetime import date, datetime, timezone

from pyspark.sql.types import (BooleanType, DateType, LongType, StringType, StructField, StructType,
                               TimestampType)

RULEBOOK_PATH = "../rules/data_quality_rules.json"
RESULTS_TABLE = "workspace.garighor.dq_check_results"
RULE_TYPES = {"fail_when", "not_empty", "unique"}
SEVERITIES = {"error", "warn"}

with open(RULEBOOK_PATH) as rulebook_file:
    RULEBOOK = json.load(rulebook_file)

_names = [rule["name"] for rule in RULEBOOK["rules"]]
if len(_names) != len(set(_names)):
    raise ValueError("Rule names in the rulebook must be unique")
for _rule in RULEBOOK["rules"]:
    if _rule["type"] not in RULE_TYPES or _rule["severity"] not in SEVERITIES:
        raise ValueError(f"Unknown type or severity in rule {_rule['name']}")

RESULT_SCHEMA = StructType([
    StructField("run_date", DateType()),
    StructField("job_run_id", StringType()),
    StructField("layer", StringType()),
    StructField("rule", StringType()),
    StructField("dataset", StringType()),
    StructField("severity", StringType()),
    StructField("description", StringType()),
    StructField("failed_rows", LongType()),
    StructField("passed", BooleanType()),
    StructField("rulebook_version", StringType()),
    StructField("checked_at", TimestampType()),
])
RESULT_DOC = {
    "run_date": "Export day the job ran for",
    "job_run_id": "Databricks job run id",
    "layer": "bronze, silver or gold",
    "rule": "Rule name from the rulebook",
    "dataset": "Data the rule was checked on",
    "severity": "error stops the job, warn is only recorded",
    "description": "What the rule checks",
    "failed_rows": "Rows that broke the rule (1 for an empty dataset)",
    "passed": "True when no row broke the rule",
    "rulebook_version": "Version of data_quality_rules.json",
    "checked_at": "When the rule was checked",
}


def run_rules(layer, datasets, run_date, job_run_id):
    checked_at = datetime.now(timezone.utc)
    results = []
    # Only the rules of this layer whose dataset is passed in; a layer can run its rules in steps
    for rule in (r for r in RULEBOOK["rules"] if r["layer"] == layer and r["dataset"] in datasets):
        df = datasets[rule["dataset"]]
        if rule["type"] == "not_empty":
            failed = 0 if df.limit(1).count() else 1
        elif rule["type"] == "unique":
            failed = df.groupBy(rule["key"]).count().where("count > 1").count()
        else:
            failed = df.where(rule["fail_when"]).count()
        results.append((
            date.fromisoformat(run_date), job_run_id, layer, rule["name"], rule["dataset"],
            rule["severity"], rule["description"], int(failed), failed == 0, RULEBOOK["version"], checked_at,
        ))

    result_df = spark.createDataFrame(results, RESULT_SCHEMA)
    result_df.write.mode("append").saveAsTable(RESULTS_TABLE)
    spark.sql(f"COMMENT ON TABLE {RESULTS_TABLE} IS 'Result of every data quality rule on every job run'")
    for name, text in RESULT_DOC.items():
        spark.sql(f"ALTER TABLE {RESULTS_TABLE} ALTER COLUMN {name} COMMENT '{text}'")
    display(result_df.select("rule", "severity", "failed_rows", "passed", "description"))

    errors = {r[3]: r[7] for r in results if not r[8] and r[5] == "error"}
    warnings = {r[3]: r[7] for r in results if not r[8] and r[5] == "warn"}
    print(json.dumps({"layer": layer, "run_date": run_date, "rules": len(results), "errors": errors, "warnings": warnings}))
    if errors:
        raise ValueError(f"{layer} data quality rules failed for {run_date}: {errors}")
