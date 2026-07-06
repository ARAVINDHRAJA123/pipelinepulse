"""CLI: `pulse --dbt-results target/run_results.json --airflow-logs logs/ --project my-gcp-project`"""
from __future__ import annotations

import argparse

from .sources import from_dbt_run_results, from_bigquery_jobs, from_airflow_log_dir
from .triage import render_markdown


def main() -> None:
    p = argparse.ArgumentParser(description="Triage dbt, BigQuery, and Airflow health into one ranked report.")
    p.add_argument("--dbt-results", default="target/run_results.json", help="Path to dbt's run_results.json")
    p.add_argument("--airflow-logs", default=None, help="Path to an Airflow task-log directory")
    p.add_argument("--project", default=None, help="GCP project for BigQuery job health (defaults to $GCP_PROJECT)")
    p.add_argument("--skip-bigquery", action="store_true", help="Skip the BigQuery check entirely")
    p.add_argument("--out", default=None, help="Write the report to this file instead of stdout")
    args = p.parse_args()

    issues = []
    issues += from_dbt_run_results(args.dbt_results)
    if args.airflow_logs:
        issues += from_airflow_log_dir(args.airflow_logs)
    if not args.skip_bigquery:
        issues += from_bigquery_jobs(args.project)

    report = render_markdown(issues)
    if args.out:
        with open(args.out, "w") as f:
            f.write(report)
        print(f"Report written to {args.out}")
    else:
        print(report)


if __name__ == "__main__":
    main()
