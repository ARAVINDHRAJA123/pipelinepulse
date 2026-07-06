import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pulse.sources import from_dbt_run_results, from_airflow_log_dir, from_bigquery_jobs
from pulse.triage import rank, render_markdown, Issue


def _write_run_results(results):
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    json.dump({"results": results}, tmp)
    tmp.close()
    return tmp.name


def test_missing_dbt_file_returns_empty():
    assert from_dbt_run_results("/nonexistent/path.json") == []


def test_dbt_failure_parsed():
    path = _write_run_results([
        {"unique_id": "test.my_project.not_null_orders_id", "status": "fail", "message": "3 rows failed"},
        {"unique_id": "model.my_project.stg_orders", "status": "success"},
    ])
    issues = from_dbt_run_results(path)
    assert len(issues) == 1
    assert issues[0].source == "dbt" and "not_null_orders_id" in issues[0].title
    os.unlink(path)


def test_dbt_error_is_high_severity_fail_is_medium():
    path = _write_run_results([
        {"unique_id": "model.p.m1", "status": "error", "message": "compile error"},
        {"unique_id": "test.p.t1", "status": "fail", "message": "assertion failed"},
    ])
    issues = from_dbt_run_results(path)
    sevs = {i.title.split(":")[0]: i.severity for i in issues}
    assert any(i.severity == "high" for i in issues)
    assert any(i.severity == "medium" for i in issues)
    os.unlink(path)


def test_missing_airflow_dir_returns_empty():
    assert from_airflow_log_dir("/nonexistent/dir") == []


def test_airflow_log_scan_finds_failure():
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "task.log"), "w") as f:
        f.write("Running...\nTask failed with exit code 1\n")
    issues = from_airflow_log_dir(d)
    assert len(issues) == 1 and issues[0].source == "airflow"


def test_bigquery_source_no_project_returns_empty():
    assert from_bigquery_jobs(project="") == []


def test_rank_sorts_by_severity():
    issues = [
        Issue("dbt", "low", "a", "d"),
        Issue("bigquery", "high", "b", "d"),
        Issue("airflow", "medium", "c", "d"),
    ]
    ranked = rank(issues)
    assert [i.severity for i in ranked] == ["high", "medium", "low"]


def test_render_markdown_no_issues():
    assert "No issues found" in render_markdown([])


def test_render_markdown_groups_by_severity():
    issues = [Issue("dbt", "high", "Broken test", "detail here")]
    md = render_markdown(issues)
    assert "1 issue(s)" in md and "HIGH" in md and "Broken test" in md
