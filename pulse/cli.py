"""CLI: `pulse --dbt-results target/run_results.json --airflow-logs logs/ --project my-gcp-project`

Exit codes: 0 = OK, 1 = issues found (--fail-on-issues), 2 = a source could not be read or checked.
"""
from __future__ import annotations

import argparse
import os
import sys

from .sources import SourceError, from_airflow_log_dir, from_bigquery_jobs, from_dbt_run_results
from .triage import render_json, render_markdown

EXIT_ISSUES_FOUND = 1
EXIT_ERROR = 2
DEFAULT_DBT_RESULTS = "target/run_results.json"


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Triage dbt, BigQuery, and Airflow health into one ranked report.")
    p.add_argument("--dbt-results", default=None, help="Path to dbt's run_results.json (default target/run_results.json, skipped if absent)")
    p.add_argument("--airflow-logs", default=None, help="Path to an Airflow task-log directory")
    p.add_argument("--project", default=None, help="GCP project for BigQuery job health (defaults to $GCP_PROJECT)")
    p.add_argument("--skip-bigquery", action="store_true", help="Skip the BigQuery check entirely")
    p.add_argument("--format", choices=("markdown", "json"), default="markdown", help="Output format (default markdown)")
    p.add_argument("--fail-on-issues", action="store_true", help="Exit 1 if any triage issues are found, or 2 if a source could not be checked")
    p.add_argument("--out", default=None, help="Write the report to this file instead of stdout")
    args = p.parse_args(argv)

    for flag, path, is_dir in (("--dbt-results", args.dbt_results, False), ("--airflow-logs", args.airflow_logs, True)):
        if path and not (os.path.isdir(path) if is_dir else os.path.isfile(path)):
            print(f"Error: {flag} path not found: {path}", file=sys.stderr)
            sys.exit(EXIT_ERROR)

    issues = []
    try:
        issues += from_dbt_run_results(args.dbt_results or DEFAULT_DBT_RESULTS)
        if args.airflow_logs:
            issues += from_airflow_log_dir(args.airflow_logs)
    except SourceError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(EXIT_ERROR)
    if not args.skip_bigquery:
        issues += from_bigquery_jobs(args.project)

    report = render_json(issues) if args.format == "json" else render_markdown(issues)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Report written to {args.out}")
    else:
        print(report)

    if args.fail_on_issues:
        if any(not i.source_error for i in issues):
            sys.exit(EXIT_ISSUES_FOUND)
        if issues:
            sys.exit(EXIT_ERROR)


if __name__ == "__main__":
    main()
