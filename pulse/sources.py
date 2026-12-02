"""
Data sources PipelinePulse triages. Each returns a list of Issue objects.
Kept as separate, independently-callable functions so any one source can
be missing (e.g. no dbt run in this repo, no BigQuery access) without
breaking the others — a real pipeline rarely has every signal available
at once, and the tool should degrade gracefully, not crash.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class Issue:
    source: str          # "dbt" | "bigquery" | "airflow"
    severity: str        # "high" | "medium" | "low"
    title: str
    detail: str
    timestamp: datetime | None = None
    source_error: bool = False  # True when the source itself could not be checked


class SourceError(Exception):
    """A source exists but could not be read (e.g. malformed run_results.json)."""


def from_dbt_run_results(path: str) -> list[Issue]:
    """Parse dbt's own run_results.json artifact (produced by every
    `dbt build`/`dbt test` run) for failed tests and models."""
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise SourceError(f"Could not read dbt results {path}: {e}") from e

    issues = []
    for r in data.get("results", []):
        status = r.get("status")
        if status in ("fail", "error"):
            node = r.get("unique_id", "unknown node")
            kind = "test" if node.startswith("test.") else "model"
            sev = "high" if status == "error" else "medium"
            issues.append(Issue(
                source="dbt", severity=sev,
                title=f"dbt {kind} {status}: {node.split('.')[-1]}",
                detail=r.get("message") or f"{kind} '{node}' finished with status '{status}'.",
            ))
    return issues


def from_bigquery_jobs(project: str | None = None, window_days: int = 1) -> list[Issue]:
    """Recent failed BigQuery jobs — reuses the same INFORMATION_SCHEMA
    approach as bq-cost-sentinel, but for errors instead of cost."""
    project = project or os.environ.get("GCP_PROJECT", "")
    if not project:
        return []
    try:
        from google.cloud import bigquery
    except ImportError:
        return []

    sql = f"""
    SELECT query, error_result.message AS error_message, creation_time
    FROM `region-us`.INFORMATION_SCHEMA.JOBS_BY_PROJECT
    WHERE creation_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL @days DAY)
      AND job_type = 'QUERY' AND state = 'DONE' AND error_result IS NOT NULL
    ORDER BY creation_time DESC LIMIT 50
    """
    try:
        client = bigquery.Client(project=project)
        job_config = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("days", "INT64", window_days)]
        )
        rows = client.query(sql, job_config=job_config).result()
        return [
            Issue(
                source="bigquery", severity="high",
                title="Failed BigQuery job",
                detail=f"{row['error_message']} — query: {' '.join((row['query'] or '').split())[:100]}...",
                timestamp=row["creation_time"],
            )
            for row in rows
        ]
    except Exception as e:
        return [Issue(source="bigquery", severity="low",
                       title="Could not check BigQuery job history",
                       detail=f"{type(e).__name__}: {e}", source_error=True)]


def from_airflow_log_dir(path: str) -> list[Issue]:
    """Lightweight scan of Airflow task log files for 'FAILED' markers.
    A full Airflow REST API integration is out of scope for this MVP —
    this covers the common case of a locally-accessible logs/ directory."""
    if not os.path.isdir(path):
        return []
    issues = []
    for root, _, files in os.walk(path):
        for fname in files:
            if fname.endswith(".log"):
                fpath = os.path.join(root, fname)
                try:
                    with open(fpath, encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                except OSError:
                    continue
                if "FAILED" in content or "Task failed" in content:
                    issues.append(Issue(
                        source="airflow", severity="high",
                        title=f"Airflow task failure: {fname}",
                        detail=f"Found a failure marker in {fpath}",
                    ))
    return issues
