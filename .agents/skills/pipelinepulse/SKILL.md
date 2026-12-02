---
name: pipelinepulse
description: Triage dbt run_results.json, BigQuery failed jobs, and Airflow task logs into one severity-ranked Markdown or JSON report.
---
# PipelinePulse Triage Skill

Use this playbook to get a unified severity-ranked summary of data-pipeline failures.

## Workflow
1. **Run triage:** Execute `pulse --dbt-results target/run_results.json --airflow-logs logs/ --format markdown` (add `--skip-bigquery` for offline runs or `--format json` for structured output).
2. **CI gating:** Pass `--fail-on-issues` to exit non-zero whenever any dbt, BigQuery, or Airflow failure is detected.
3. **Escalate root causes:** Hand off dbt test failures to `data-quality-agent` and expensive SQL failures to `sql-review-agent`.
