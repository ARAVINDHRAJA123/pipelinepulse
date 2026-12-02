"""Tests for pipelinepulse CLI JSON output and CI failure gate."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from pulse import cli
from pulse.sources import Issue


def test_cli_json_and_fail_on_issues(tmp_path: Path, capsys) -> None:
    rr = tmp_path / "run_results.json"
    rr.write_text(
        json.dumps(
            {
                "results": [
                    {
                        "unique_id": "test.proj.not_null_orders_id",
                        "status": "fail",
                        "message": "Got 4 results",
                        "failures": 4,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(SystemExit) as exc:
        cli.main(["--dbt-results", str(rr), "--skip-bigquery", "--format", "json", "--fail-on-issues"])
    assert exc.value.code == 1
    data = json.loads(capsys.readouterr().out)
    assert data["issue_count"] == 1
    assert data["issues"][0]["source"] == "dbt"

    # Clean run exits 0
    clean_rr = tmp_path / "clean.json"
    clean_rr.write_text(json.dumps({"results": []}), encoding="utf-8")
    cli.main(["--dbt-results", str(clean_rr), "--skip-bigquery", "--format", "json", "--fail-on-issues"])
    clean_data = json.loads(capsys.readouterr().out)
    assert clean_data["issue_count"] == 0


def test_cli_source_errors_exit_2_not_issue_code(tmp_path: Path, capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        cli.main(["--dbt-results", str(tmp_path / "typo.json"), "--skip-bigquery"])
    assert exc.value.code == cli.EXIT_ERROR == 2
    assert "not found" in capsys.readouterr().err

    with pytest.raises(SystemExit) as exc:
        cli.main(["--airflow-logs", str(tmp_path / "nope"), "--skip-bigquery"])
    assert exc.value.code == 2

    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        cli.main(["--dbt-results", str(bad), "--skip-bigquery"])
    assert exc.value.code == 2

    clean = tmp_path / "clean.json"
    clean.write_text(json.dumps({"results": []}), encoding="utf-8")
    err_issue = Issue(source="bigquery", severity="low", title="Could not check BigQuery job history",
                      detail="Forbidden", source_error=True)
    with patch("pulse.cli.from_bigquery_jobs", return_value=[err_issue]):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--dbt-results", str(clean), "--fail-on-issues", "--format", "json"])
    assert exc.value.code == 2
    capsys.readouterr()

    fail_rr = tmp_path / "fail.json"
    fail_rr.write_text(json.dumps({"results": [{"unique_id": "test.p.t", "status": "fail"}]}), encoding="utf-8")
    with patch("pulse.cli.from_bigquery_jobs", return_value=[err_issue]):
        with pytest.raises(SystemExit) as exc:
            cli.main(["--dbt-results", str(fail_rr), "--fail-on-issues", "--format", "json"])
    assert exc.value.code == 1


def test_cli_missing_default_dbt_results_is_not_an_error(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    cli.main(["--skip-bigquery", "--fail-on-issues", "--format", "json"])
    assert json.loads(capsys.readouterr().out)["issue_count"] == 0
