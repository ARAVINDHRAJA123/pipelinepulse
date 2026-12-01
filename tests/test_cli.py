"""Tests for pipelinepulse CLI JSON output and CI failure gate."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pulse import cli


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
